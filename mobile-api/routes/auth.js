const router = require("express").Router();
const jwt = require("jsonwebtoken");
const { body, validationResult } = require("express-validator");
const User = require("../models/User");
const { verifyPassword, hashPassword } = require("../utils/password");

// ─── POST /api/auth/register ────────────────────────────────────────────────
router.post(
  "/register",
  [
    body("username")
      .trim()
      .isLength({ min: 3 })
      .withMessage("Username must be at least 3 characters"),
    body("email")
      .isEmail()
      .normalizeEmail()
      .withMessage("Valid email required"),
    body("password")
      .isLength({ min: 6 })
      .withMessage("Password must be at least 6 characters"),
    body("full_name").optional().trim(),
  ],
  async (req, res) => {
    try {
      const errors = validationResult(req);
      if (!errors.isEmpty()) {
        return res
          .status(400)
          .json({ success: false, error: errors.array()[0].msg });
      }

      const { username, email, password, full_name } = req.body;

      // Check duplicates
      const existingUser = await User.findOne({
        $or: [{ username }, { email }],
      });
      if (existingUser) {
        const field = existingUser.username === username ? "Username" : "Email";
        return res
          .status(409)
          .json({ success: false, error: `${field} already exists` });
      }

      // Hash with bcrypt
      const hashedPassword = await hashPassword(password);

      const user = await User.create({
        username,
        email,
        password: hashedPassword,
        role: "student", // Mobile registration is always student
        full_name: full_name || null,
      });

      // Generate JWT
      const token = jwt.sign(
        { id: user._id.toString(), username: user.username, role: user.role },
        process.env.JWT_SECRET,
        { expiresIn: "30d" },
      );

      res.status(201).json({
        success: true,
        data: {
          token,
          user: {
            id: user._id.toString(),
            username: user.username,
            email: user.email,
            role: user.role,
            full_name: user.full_name,
          },
        },
      });
    } catch (err) {
      console.error("[AUTH] Register error:", err);
      res.status(500).json({ success: false, error: "Registration failed" });
    }
  },
);

// ─── POST /api/auth/login ───────────────────────────────────────────────────
router.post(
  "/login",
  [
    body("username").trim().notEmpty().withMessage("Username required"),
    body("password").notEmpty().withMessage("Password required"),
  ],
  async (req, res) => {
    try {
      const errors = validationResult(req);
      if (!errors.isEmpty()) {
        return res
          .status(400)
          .json({ success: false, error: errors.array()[0].msg });
      }

      const { username, password } = req.body;
      console.log("[AUTH] Login attempt for:", username);

      const user = await User.findOne({ username });
      if (!user) {
        console.log("[AUTH] User not found:", username);
        return res
          .status(401)
          .json({ success: false, error: "Invalid username or password" });
      }

      console.log("[AUTH] User found, password hash format:", user.password?.substring(0, 20) + "...");

      // Verify password (supports Werkzeug + bcrypt)
      const isValid = await verifyPassword(user.password, password);
      console.log("[AUTH] Password verification result:", isValid);

      if (!isValid) {
        return res
          .status(401)
          .json({ success: false, error: "Invalid username or password" });
      }

      const token = jwt.sign(
        { id: user._id.toString(), username: user.username, role: user.role },
        process.env.JWT_SECRET,
        { expiresIn: "30d" },
      );

      console.log("[AUTH] Login successful for:", username);

      res.json({
        success: true,
        data: {
          token,
          user: {
            id: user._id.toString(),
            username: user.username,
            email: user.email,
            role: user.role,
            full_name: user.full_name,
            profile_image: user.profile_image,
          },
        },
      });
    } catch (err) {
      console.error("[AUTH] Login error:", err);
      res.status(500).json({ success: false, error: "Login failed" });
    }
  },
);

module.exports = router;
