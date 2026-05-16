const mongoose = require("mongoose");

const resultSchema = new mongoose.Schema(
  {
    assignment_id: { type: String, required: true },
    student_id: { type: String, required: true },
    test_id: { type: String, required: true },
    score: { type: Number, required: true },
    total_questions: { type: Number, required: true },
    percentage: { type: Number, required: true },
    time_taken: { type: Number, default: null },
    completed_at: { type: Date, default: Date.now },
  },
  { collection: "results" },
);

module.exports = mongoose.model("Result", resultSchema);
