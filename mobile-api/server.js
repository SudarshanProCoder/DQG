require("dotenv").config();
const express = require("express");
const cors = require("cors");
const connectDB = require("./config/db");

const app = express();

// Connect to MongoDB Atlas (shared with Flask)
connectDB();

// Middleware
app.use(cors());
app.use(express.json({ limit: "10mb" }));

// Health check
app.get("/api/health", (_req, res) => {
  res.json({
    success: true,
    message: "DQG Mobile API is running",
    timestamp: new Date(),
  });
});

// Routes
app.use("/api/auth", require("./routes/auth"));
app.use("/api/student", require("./routes/student"));
app.use("/api/student/profile", require("./routes/profile"));

// 404 handler
app.use((_req, res) => {
  res.status(404).json({ success: false, error: "Endpoint not found" });
});

// Error handler
app.use((err, _req, res, _next) => {
  // Handle JSON parse errors from express.json()
  if (err.type === "entity.parse.failed") {
    console.error("[ERROR] Invalid JSON body:", err.body);
    return res.status(400).json({ success: false, error: "Invalid JSON in request body" });
  }
  console.error("[ERROR]", err.message);
  console.error(err.stack);
  res.status(500).json({ success: false, error: "Internal server error" });
});

const PORT = process.env.PORT || 3001;
app.listen(PORT, "0.0.0.0", () => {
  console.log(`[INFO] DQG Mobile API running on port ${PORT}`);
});
