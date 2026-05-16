const mongoose = require("mongoose");

const testSchema = new mongoose.Schema(
  {
    title: { type: String, required: true },
    description: { type: String, default: null },
    teacher_id: { type: String, required: true },
    num_questions: { type: Number, default: 10 },
    question_ids: { type: [String], default: [] },
    is_active: { type: Boolean, default: true },
    created_at: { type: Date, default: Date.now },
  },
  { collection: "tests" },
);

module.exports = mongoose.model("Test", testSchema);
