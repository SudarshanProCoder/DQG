const jwt = require("jsonwebtoken");

/**
 * JWT authentication middleware.
 * Expects header: Authorization: Bearer <token>
 * Attaches req.user = { id, username, role }
 */
const auth = (req, res, next) => {
  const header = req.headers.authorization;
  if (!header || !header.startsWith("Bearer ")) {
    return res.status(401).json({ success: false, error: "No token provided" });
  }

  const token = header.split(" ")[1];
  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    req.user = decoded; // { id, username, role }
    next();
  } catch (err) {
    return res
      .status(401)
      .json({ success: false, error: "Invalid or expired token" });
  }
};

/**
 * Role-based guard – only allows students.
 */
const studentOnly = (req, res, next) => {
  if (req.user.role !== "student") {
    return res.status(403).json({ success: false, error: "Students only" });
  }
  next();
};

module.exports = { auth, studentOnly };
