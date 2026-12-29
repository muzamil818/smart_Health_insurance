const express = require("express");

const router = express.Router();
const AI_URL = process.env.AI_SERVICE_URL || "http://localhost:8001";

router.post("/ask", async (req, res) => {
  const question = (req.body.question || "").trim();
  if (!question) {
    return res.status(400).json({ message: "Question is required" });
  }

  try {
    const response = await fetch(`${AI_URL}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal: AbortSignal.timeout(90000),
    });
    if (!response.ok) throw new Error(`AI service returned ${response.status}`);
    res.json(await response.json());
  } catch (error) {
    console.error("AI service error:", error.message);
    res.status(502).json({ message: "The AI service is unavailable right now." });
  }
});

module.exports = router;