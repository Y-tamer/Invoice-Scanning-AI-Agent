
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../Services/api";
import "./login.css";

function Login() {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");

    const navigate = useNavigate();

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");

        try {
            const response = await api.post("/auth/login", {
                email,
                password,
            });

            localStorage.setItem(
                "access_token",
                response.data.access_token
            );

            navigate("/dashboard");

        } catch (err: any) {
            setError(
                err.response?.data?.detail || "Login failed. Please try again."
            );
        }
    };

    return (
        <div className="login-container">
            <div className="login-brand">
                <img src="/favicon.svg" alt="" />
                <h1>Invoice Intelligence</h1>
                <p>
                    Automate invoice processing with AI.
                    Extract, validate, and manage your invoices
                    in one place.
                </p>
            </div>

            <div className="login-form-container">
                <form className="login-form" onSubmit={handleLogin}>
                    <h2>Welcome Back</h2>
                    <p>Sign in to your account</p>

                    <label>Email Address</label>
                    <input
                        type="email"
                        placeholder="Enter your email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        required
                    />

                    <label>Password</label>
                    <input
                        type="password"
                        placeholder="Enter your password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                    />

                    {error && <p>{error}</p>}

                    <button type="submit">Login</button>

                    <p>
                        Don't have an account?{" "}
                        <Link to="/register">Create an account</Link>
                    </p>
                </form>
            </div>
        </div>
    );
}

export default Login;

