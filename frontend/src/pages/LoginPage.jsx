import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";

export default function LoginPage() {
  const { user, signInWithEmail, signInWithGoogle, signUpWithEmail } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [createMode, setCreateMode] = useState(false);

  if (user) {
    return <Navigate to="/" replace />;
  }

  const submit = async (event) => {
    event.preventDefault();
    if (createMode) {
      await signUpWithEmail(email, password);
    } else {
      await signInWithEmail(email, password);
    }
  };

  return (
    <div className="screen-center">
      <form className="panel auth-panel" onSubmit={submit}>
        <p className="eyebrow">FairSight</p>
        <h2>Sign in</h2>
        <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password"
        />
        <button type="submit">{createMode ? "Create account" : "Sign in"}</button>
        <button type="button" className="secondary-button" onClick={() => signInWithGoogle()}>
          Continue with Google
        </button>
        <button
          type="button"
          className="link-button"
          onClick={() => setCreateMode((current) => !current)}
        >
          {createMode ? "Already have an account?" : "Need an account?"}
        </button>
      </form>
    </div>
  );
}

