
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../Services/api";
import "./login.css";

function Register() {
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [error, setError] = useState("");

    const navigate = useNavigate();

    const handleRegister = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");

        if (password !== confirmPassword) {
            setError("Passwords do not match");
            return;
        }

        try {
            await api.post("/auth/register", {
                name,
                email,
                password,
            });

            navigate("/login");

        } catch (err: any) {
            setError(
                err.response?.data?.detail || "Registration failed. Please try again."
            );
        }
    };

    return (
        <div className="login-container">
            <div className="login-brand">
                <img src="/favicon.svg" alt="" />
                <h1>Invoice Intelligence</h1>
                <p>
                    Start managing your invoices with AI.
                    Automate extraction, validation, and invoice
                    processing in one place.
                </p>
            </div>

            <div className="login-form-container">
                <form className="login-form" onSubmit={handleRegister}>
                    <h2>Create Account</h2>
                    <p>Register to get started</p>

                    <label>Full Name</label>
                    <input
                        type="text"
                        placeholder="Enter your full name"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        required
                    />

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
                        placeholder="Create a password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                    />

                    <label>Confirm Password</label>
                    <input
                        type="password"
                        placeholder="Confirm your password"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        required
                    />

                    {error && <p>{error}</p>}

                    <button type="submit">Create Account</button>

                    <p>
                        Already have an account?{" "}
                        <Link to="/login">Login</Link>
                    </p>
                </form>
            </div>
        </div>
    );
}

export default Register;

