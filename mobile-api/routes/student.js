const router = require("express").Router();
const mongoose = require("mongoose");
const { auth, studentOnly } = require("../middleware/auth");
const Assignment = require("../models/Assignment");
const Test = require("../models/Test");
const Question = require("../models/Question");
const Answer = require("../models/Answer");
const Result = require("../models/Result");

router.use(auth, studentOnly);

router.get("/dashboard", async (req, res) => {
  try {
    const uid = req.user.id;

    const totalAssigned = await Assignment.countDocuments({
      student_id: uid,
      is_completed: false,
    });
    const totalCompleted = await Result.countDocuments({ student_id: uid });
    const avgResult = await Result.aggregate([
      { $match: { student_id: uid } },
      { $group: { _id: null, avg: { $avg: "$percentage" } } },
    ]);
    const avgScore =
      avgResult.length > 0 && avgResult[0].avg != null
        ? Math.round(avgResult[0].avg * 100) / 100
        : 0;

    const recentResults = await Result.find({ student_id: uid })
      .sort({ completed_at: -1 })
      .limit(10)
      .lean();

    const testIds = [...new Set(recentResults.map((r) => r.test_id))];
    const tests = await Test.find({
      _id: { $in: testIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();
    const testMap = {};
    tests.forEach((t) => {
      testMap[t._id.toString()] = t;
    });
    recentResults.forEach((r) => {
      r.test = testMap[r.test_id] || null;
    });

    res.json({
      success: true,
      data: {
        kpi: { totalAssigned, totalCompleted, avgScore },
        recentResults,
      },
    });
  } catch (err) {
    console.error("[STUDENT] Dashboard error:", err);
    res.status(500).json({ success: false, error: "Failed to load dashboard" });
  }
});

router.get("/assignments", async (req, res) => {
  try {
    const assignments = await Assignment.find({
      student_id: req.user.id,
      is_completed: false,
    })
      .sort({ assigned_at: -1 })
      .lean();

    // Attach test info
    const testIds = [...new Set(assignments.map((a) => a.test_id))];
    const tests = await Test.find({
      _id: { $in: testIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();
    const testMap = {};
    tests.forEach((t) => {
      testMap[t._id.toString()] = t;
    });

    const result = assignments.map((a) => ({
      _id: a._id,
      test_id: a.test_id,
      assigned_at: a.assigned_at,
      due_date: a.due_date,
      test: testMap[a.test_id]
        ? {
            title: testMap[a.test_id].title,
            description: testMap[a.test_id].description,
            num_questions: testMap[a.test_id].num_questions,
            total_questions: (testMap[a.test_id].question_ids || []).length,
          }
        : null,
    }));

    res.json({ success: true, data: result });
  } catch (err) {
    console.error("[STUDENT] Assignments error:", err);
    res
      .status(500)
      .json({ success: false, error: "Failed to load assignments" });
  }
});

// ─── GET /api/student/test/:assignmentId ────────────────────────────────────
// Returns questions for a specific assignment (without correct_answer)
router.get("/test/:assignmentId", async (req, res) => {
  try {
    const assignment = await Assignment.findById(
      req.params.assignmentId,
    ).lean();
    if (!assignment) {
      return res
        .status(404)
        .json({ success: false, error: "Assignment not found" });
    }
    if (assignment.student_id !== req.user.id) {
      return res.status(403).json({ success: false, error: "Access denied" });
    }
    if (assignment.is_completed) {
      return res
        .status(400)
        .json({ success: false, error: "Test already completed" });
    }

    const test = await Test.findById(assignment.test_id).lean();
    if (!test) {
      return res.status(404).json({ success: false, error: "Test not found" });
    }

    // Select questions (deterministic per student)
    const allQIds = test.question_ids || [];
    const numQ = Math.min(test.num_questions || 10, allQIds.length);

    // Deterministic shuffle based on student_id
    const seed = hashCode(assignment.student_id + allQIds.length);
    const shuffled = seededShuffle([...allQIds], seed);
    const selectedIds = shuffled.slice(0, numQ);

    const questions = await Question.find({
      _id: { $in: selectedIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();

    // Remove correct_answer from response (prevent cheating)
    const safeQuestions = questions.map((q) => ({
      _id: q._id,
      question_text: q.question_text,
      option_a: q.option_a,
      option_b: q.option_b,
      option_c: q.option_c,
      option_d: q.option_d,
      bl_level: q.bl_level,
      difficulty: q.difficulty,
      topic: q.topic,
    }));

    res.json({
      success: true,
      data: {
        assignment_id: assignment._id,
        test: { title: test.title, description: test.description },
        num_questions: numQ,
        questions: safeQuestions,
      },
    });
  } catch (err) {
    console.error("[STUDENT] Get test error:", err);
    res.status(500).json({ success: false, error: "Failed to load test" });
  }
});

// ─── POST /api/student/test/:assignmentId/submit ────────────────────────────
// Body: { answers: { "<question_id>": "A", ... }, time_taken: 120 }
router.post("/test/:assignmentId/submit", async (req, res) => {
  try {
    const assignment = await Assignment.findById(req.params.assignmentId);
    if (!assignment) {
      return res
        .status(404)
        .json({ success: false, error: "Assignment not found" });
    }
    if (assignment.student_id !== req.user.id) {
      return res.status(403).json({ success: false, error: "Access denied" });
    }
    if (assignment.is_completed) {
      return res
        .status(400)
        .json({ success: false, error: "Test already submitted" });
    }

    const { answers = {}, time_taken = null, tab_switch_count = 0, tab_switch_log = [] } = req.body;
    const test = await Test.findById(assignment.test_id).lean();
    if (!test) {
      return res.status(404).json({ success: false, error: "Test not found" });
    }

    // Get selected questions (same deterministic selection)
    const allQIds = test.question_ids || [];
    const numQ = Math.min(test.num_questions || 10, allQIds.length);
    const seed = hashCode(assignment.student_id + allQIds.length);
    const shuffled = seededShuffle([...allQIds], seed);
    const selectedIds = shuffled.slice(0, numQ);

    // Fetch questions with correct answers
    const questions = await Question.find({
      _id: { $in: selectedIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();
    const qMap = {};
    questions.forEach((q) => {
      qMap[q._id.toString()] = q;
    });

    // Grade answers
    let correct = 0;
    const total = selectedIds.length;
    const answerDocs = [];

    for (const qid of selectedIds) {
      const q = qMap[qid];
      if (!q) continue;

      const studentAns = (answers[qid] || "").toUpperCase().slice(0, 1);
      const isCorrect = studentAns === (q.correct_answer || "");
      if (isCorrect) correct++;

      answerDocs.push({
        assignment_id: assignment._id.toString(),
        question_id: qid,
        student_answer: studentAns || null,
        is_correct: isCorrect,
        answered_at: new Date(),
      });
    }

    // Save answers
    if (answerDocs.length > 0) {
      await Answer.insertMany(answerDocs);
    }

    // Save result
    const percentage =
      total > 0 ? Math.round((correct / total) * 10000) / 100 : 0;
    const result = await Result.create({
      assignment_id: assignment._id.toString(),
      student_id: req.user.id,
      test_id: assignment.test_id,
      score: correct,
      total_questions: total,
      percentage,
      time_taken: time_taken ? parseInt(time_taken, 10) : null,
      tab_switch_count: parseInt(tab_switch_count, 10) || 0,
      tab_switch_log: Array.isArray(tab_switch_log) ? tab_switch_log : [],
    });

    // Mark assignment complete
    assignment.is_completed = true;
    assignment.completed_at = new Date();
    await assignment.save();

    res.json({
      success: true,
      data: {
        result_id: result._id.toString(),
        score: correct,
        total_questions: total,
        percentage,
        time_taken: result.time_taken,
      },
    });
  } catch (err) {
    console.error("[STUDENT] Submit test error:", err);
    res.status(500).json({ success: false, error: "Failed to submit test" });
  }
});

// ─── GET /api/student/results ───────────────────────────────────────────────
router.get("/results", async (req, res) => {
  try {
    const results = await Result.find({ student_id: req.user.id })
      .sort({ completed_at: -1 })
      .lean();

    // Attach test info
    const testIds = [...new Set(results.map((r) => r.test_id))];
    const tests = await Test.find({
      _id: { $in: testIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();
    const testMap = {};
    tests.forEach((t) => {
      testMap[t._id.toString()] = t;
    });

    results.forEach((r) => {
      r.test = testMap[r.test_id]
        ? {
            title: testMap[r.test_id].title,
            description: testMap[r.test_id].description,
          }
        : null;
    });

    res.json({ success: true, data: results });
  } catch (err) {
    console.error("[STUDENT] Results error:", err);
    res.status(500).json({ success: false, error: "Failed to load results" });
  }
});

// ─── GET /api/student/result/:resultId ──────────────────────────────────────
router.get("/result/:resultId", async (req, res) => {
  try {
    const result = await Result.findById(req.params.resultId).lean();
    if (!result) {
      return res
        .status(404)
        .json({ success: false, error: "Result not found" });
    }
    if (result.student_id !== req.user.id) {
      return res.status(403).json({ success: false, error: "Access denied" });
    }

    // Get answers with question details
    const answers = await Answer.find({
      assignment_id: result.assignment_id,
    }).lean();
    const qIds = answers.map((a) => a.question_id);
    const questions = await Question.find({
      _id: { $in: qIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();
    const qMap = {};
    questions.forEach((q) => {
      qMap[q._id.toString()] = q;
    });

    const detailedAnswers = answers.map((a) => ({
      question_id: a.question_id,
      student_answer: a.student_answer,
      is_correct: a.is_correct,
      question: qMap[a.question_id] || null,
    }));

    // Get test info
    const test = await Test.findById(result.test_id).lean();

    res.json({
      success: true,
      data: {
        result,
        test: test
          ? { title: test.title, description: test.description }
          : null,
        answers: detailedAnswers,
      },
    });
  } catch (err) {
    console.error("[STUDENT] Result detail error:", err);
    res.status(500).json({ success: false, error: "Failed to load result" });
  }
});

// ─── GET /api/student/revision ──────────────────────────────────────────────
// Returns incorrectly answered questions for revision / study material
router.get("/revision", async (req, res) => {
  try {
    const uid = req.user.id;

    // Get all assignments for this student
    const assignments = await Assignment.find({ student_id: uid }).lean();
    const aIds = assignments.map((a) => a._id.toString());

    if (aIds.length === 0) {
      return res.json({ success: true, data: [] });
    }

    // Get incorrect answers
    const incorrectAnswers = await Answer.find({
      assignment_id: { $in: aIds },
      is_correct: false,
    })
      .sort({ answered_at: -1 })
      .lean();

    // Deduplicate by question_id, keep most recent
    const seen = new Set();
    const uniqueAnswers = [];
    for (const a of incorrectAnswers) {
      if (!seen.has(a.question_id)) {
        seen.add(a.question_id);
        uniqueAnswers.push(a);
      }
      if (uniqueAnswers.length >= 30) break;
    }

    // Fetch question details
    const qIds = uniqueAnswers.map((a) => a.question_id);
    const questions = await Question.find({
      _id: { $in: qIds.map((id) => new mongoose.Types.ObjectId(id)) },
    }).lean();
    const qMap = {};
    questions.forEach((q) => {
      qMap[q._id.toString()] = q;
    });

    const cards = uniqueAnswers
      .map((a) => {
        const q = qMap[a.question_id];
        if (!q) return null;
        return {
          question_id: a.question_id,
          question_text: q.question_text,
          option_a: q.option_a,
          option_b: q.option_b,
          option_c: q.option_c,
          option_d: q.option_d,
          correct_answer: q.correct_answer,
          student_answer: a.student_answer,
          topic: q.topic || "General",
          bl_level: q.bl_level || "Remember",
          difficulty: q.difficulty || "Medium",
        };
      })
      .filter(Boolean);

    res.json({ success: true, data: cards });
  } catch (err) {
    console.error("[STUDENT] Revision error:", err);
    res
      .status(500)
      .json({ success: false, error: "Failed to load revision cards" });
  }
});

// ─── GET /api/student/leaderboard ───────────────────────────────────────────
router.get("/leaderboard", async (req, res) => {
  try {
    const pipeline = [
      {
        $group: {
          _id: "$student_id",
          avg: { $avg: "$percentage" },
          count: { $sum: 1 },
        },
      },
      { $sort: { avg: -1 } },
      { $limit: 20 },
    ];

    const rows = await Result.aggregate(pipeline);

    // Attach user info
    const userIds = rows.map((r) => r._id);
    const users = await require("../models/User")
      .find({
        _id: { $in: userIds.map((id) => new mongoose.Types.ObjectId(id)) },
      })
      .select("username full_name profile_image")
      .lean();
    const userMap = {};
    users.forEach((u) => {
      userMap[u._id.toString()] = u;
    });

    const leaderboard = rows.map((r, idx) => {
      const u = userMap[r._id] || {};
      return {
        rank: idx + 1,
        student_id: r._id,
        username: u.username || "Unknown",
        full_name: u.full_name || null,
        avg_score: Math.round((r.avg || 0) * 100) / 100,
        tests_taken: r.count,
      };
    });

    res.json({ success: true, data: leaderboard });
  } catch (err) {
    console.error("[STUDENT] Leaderboard error:", err);
    res
      .status(500)
      .json({ success: false, error: "Failed to load leaderboard" });
  }
});

function hashCode(str) {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = (hash << 5) - hash + str.charCodeAt(i);
    hash |= 0;
  }
  return Math.abs(hash);
}

function seededShuffle(arr, seed) {
  let s = seed;
  for (let i = arr.length - 1; i > 0; i--) {
    s = (s * 16807 + 0) % 2147483647;
    const j = s % (i + 1);
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}
// ---------- AI Chatbot ----------

router.post("/chat", async (req, res) => {
  try {
    const { prompt, context } = req.body;
    if (!prompt || !prompt.trim()) {
      return res.status(400).json({ success: false, error: "Empty prompt" });
    }

    const apiKey = process.env.GEMINI_API_KEY;
    if (!apiKey) {
      return res.status(500).json({
        success: false,
        error: "AI assistant is not configured. GEMINI_API_KEY is missing.",
      });
    }

    const modelName = process.env.GEMINI_MODEL_NAME || "gemini-2.0-flash";
    const systemPrompt =
      "You are a concise, friendly AI study mentor for engineering students. " +
      "Explain concepts clearly with simple examples. " +
      "Keep answers focused and helpful (3-8 sentences). " +
      "Use bullet points for lists. Be encouraging.";

    const fullPrompt = `${systemPrompt}\n\n${
      context ? `Previous conversation:\n${context}\n\n` : ""
    }Student's question: ${prompt.trim()}\n\nAnswer:`;

    // Call Gemini API via REST
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${modelName}:generateContent?key=${apiKey}`;
    const payload = {
      contents: [{ parts: [{ text: fullPrompt }] }],
      generationConfig: {
        temperature: 0.7,
        maxOutputTokens: 1024,
      },
    };

    const fetch = (await import("node-fetch")).default;
    const apiRes = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      timeout: 30000,
    });

    if (!apiRes.ok) {
      const errBody = await apiRes.text();
      console.error("[CHAT] Gemini API error:", apiRes.status, errBody);
      return res.status(502).json({
        success: false,
        error: "AI service temporarily unavailable. Please try again.",
      });
    }

    const data = await apiRes.json();
    const answer =
      data?.candidates?.[0]?.content?.parts?.[0]?.text?.trim() ||
      "Sorry, I couldn't generate a response. Please try again.";

    res.json({ success: true, answer });
  } catch (err) {
    console.error("[CHAT] Error:", err.message);
    res.status(500).json({
      success: false,
      error: "Failed to process your question. Please try again.",
    });
  }
});

module.exports = router;
