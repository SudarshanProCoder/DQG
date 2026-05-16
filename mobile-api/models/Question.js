const mongoose = require('mongoose');

const questionSchema = new mongoose.Schema({
  question_text: { type: String, required: true },
  option_a: { type: String, required: true },
  option_b: { type: String, required: true },
  option_c: { type: String, required: true },
  option_d: { type: String, required: true },
  correct_answer: { type: String, required: true },
  bl_level: { type: String, default: 'Remember' },
  topic: { type: String, default: null },
  difficulty: { type: String, default: 'Medium' },
  creator_id: { type: String, required: true },
  created_at: { type: Date, default: Date.now },
}, { collection: 'questions' });

module.exports = mongoose.model('Question', questionSchema);
