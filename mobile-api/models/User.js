const mongoose = require("mongoose");

const userSchema = new mongoose.Schema(
  {
    username: { type: String, unique: true, required: true },
    email: { type: String, unique: true, required: true },
    password: { type: String, required: true },
    role: { type: String, enum: ["teacher", "student"], required: true },
    created_at: { type: Date, default: Date.now },
    full_name: { type: String, default: null },
    prn: { type: String, default: null },
    roll_no: { type: String, default: null },
    class_name: { type: String, default: null },
    branch: { type: String, default: null },
    phone_no: { type: String, default: null },
    mentor_name: { type: String, default: null },
    profile_image: { type: String, default: null },
  },
  { collection: "users" },
);

module.exports = mongoose.model("User", userSchema);
