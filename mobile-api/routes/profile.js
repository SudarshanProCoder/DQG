const router = require("express").Router();
const { auth, studentOnly } = require("../middleware/auth");
const User = require("../models/User");

router.use(auth, studentOnly);

// ─── GET /api/student/profile ───────────────────────────────────────────────
router.get("/", async (req, res) => {
  try {
    const user = await User.findById(req.user.id).select("-password").lean();
    if (!user) {
      return res.status(404).json({ success: false, error: "User not found" });
    }
    res.json({ success: true, data: user });
  } catch (err) {
    console.error("[PROFILE] Get error:", err);
    res.status(500).json({ success: false, error: "Failed to load profile" });
  }
});

// ─── PUT /api/student/profile ───────────────────────────────────────────────
router.put("/", async (req, res) => {
  try {
    const allowedFields = [
      "full_name",
      "prn",
      "roll_no",
      "class_name",
      "branch",
      "phone_no",
      "mentor_name",
    ];

    const updates = {};
    for (const field of allowedFields) {
      if (req.body[field] !== undefined) {
        updates[field] = (req.body[field] || "").trim();
      }
    }

    if (Object.keys(updates).length === 0) {
      return res
        .status(400)
        .json({ success: false, error: "No fields to update" });
    }

    const user = await User.findByIdAndUpdate(
      req.user.id,
      { $set: updates },
      { new: true, select: "-password" },
    ).lean();

    if (!user) {
      return res.status(404).json({ success: false, error: "User not found" });
    }

    res.json({ success: true, data: user });
  } catch (err) {
    console.error("[PROFILE] Update error:", err);
    res.status(500).json({ success: false, error: "Failed to update profile" });
  }
});

module.exports = router;
