const mongoose = require("mongoose");

const answerSchema = new mongoose.Schema(
  {
    assignment_id: { type: String, required: true },
    question_id: { type: String, required: true },
    student_answer: { type: String, default: null },
    is_correct: { type: Boolean, required: true },
    answered_at: { type: Date, default: Date.now },
  },
  { collection: "answers" },
);

module.exports = mongoose.model("Answer", answerSchema);
