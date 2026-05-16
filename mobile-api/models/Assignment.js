const mongoose = require("mongoose");

const assignmentSchema = new mongoose.Schema(
  {
    test_id: { type: String, required: true },
    student_id: { type: String, required: true },
    assigned_at: { type: Date, default: Date.now },
    due_date: { type: Date, default: null },
    is_completed: { type: Boolean, default: false },
    completed_at: { type: Date, default: null },
  },
  { collection: "assignments" },
);

module.exports = mongoose.model("Assignment", assignmentSchema);
