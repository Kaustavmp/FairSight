import { httpsCallable } from "firebase/functions";
import { useState } from "react";
import { functions } from "../lib/firebase";

export default function GeminiChat() {
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const ask = async () => {
    if (!question.trim()) return;
    setLoading(true);
    const nextQuestion = question;
    setMessages((current) => [...current, { role: "user", text: nextQuestion }]);
    setQuestion("");

    try {
      const callable = httpsCallable(functions, "geminiExplain");
      const result = await callable({ question: nextQuestion });
      setMessages((current) => [...current, { role: "assistant", text: result.data.answer }]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        { role: "assistant", text: error.message || "Explanation service unavailable." }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={`chat-widget ${open ? "open" : ""}`}>
      <button className="chat-toggle" onClick={() => setOpen((current) => !current)}>
        Explainability Bot
      </button>
      {open && (
        <div className="chat-panel">
          <div className="chat-messages">
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`chat-bubble ${message.role}`}>
                {message.text}
              </div>
            ))}
          </div>
          <div className="chat-input-row">
            <input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Why is my disparate impact score low?"
            />
            <button onClick={ask} disabled={loading}>
              Send
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

