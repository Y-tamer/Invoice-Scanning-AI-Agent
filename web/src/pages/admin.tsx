
import { useState } from "react";
import { Link } from "react-router-dom";
import "./dashboard.css";
import "./admin.css";

const users = [
    { name: "Ahmed Mohamed", email: "ahmed@example.com", role: "User" },
    { name: "Sara Ali", email: "sara@example.com", role: "User" },
    { name: "Omar Hassan", email: "omar@example.com", role: "Admin" },
];

function Admin() {
    const [selectedModel, setSelectedModel] = useState("gemini-2.5-flash");

    return (
        <div className="dashboard-container">

            <aside className="dashboard-sidebar">
                <h2 className="brand-lockup"><img src="/favicon.svg" alt="" />Invoice Intelligence</h2>

                <nav>
                    <Link to="/dashboard">User Dashboard</Link>
                    <Link to="/invoices">Invoices</Link>
                    <Link to="/admin" className="active">Admin Panel</Link>
                    <Link to="/login">Logout</Link>
                </nav>
            </aside>

            <main className="dashboard-main">

                <header className="dashboard-header">
                    <div>
                        <h1>Admin Dashboard</h1>
                        <p>Monitor AI performance and manage your system.</p>
                    </div>

                    <span className="user-label">Administrator</span>
                </header>

                {/* System statistics */}
                <section className="statistics-grid">
                    <div className="stat-card">
                        <h3>Total Requests</h3>
                        <h2>1,250</h2>
                        <p>All processing requests</p>
                    </div>

                    <div className="stat-card">
                        <h3>Successful Requests</h3>
                        <h2>1,180</h2>
                        <p>94.4% success rate</p>
                    </div>

                    <div className="stat-card">
                        <h3>Failed Requests</h3>
                        <h2>70</h2>
                        <p>5.6% failure rate</p>
                    </div>

                    <div className="stat-card">
                        <h3>Average Latency</h3>
                        <h2>2.4s</h2>
                        <p>Average processing time</p>
                    </div>
                </section>

                {/* AI usage */}
                <section className="admin-section">
                    <h2>AI Usage & Costs</h2>

                    <div className="usage-grid">
                        <div className="usage-card">
                            <h3>Input Tokens</h3>
                            <h2>850,000</h2>
                        </div>

                        <div className="usage-card">
                            <h3>Output Tokens</h3>
                            <h2>320,000</h2>
                        </div>

                        <div className="usage-card">
                            <h3>Estimated API Cost</h3>
                            <h2>$12.50</h2>
                        </div>

                        <div className="usage-card">
                            <h3>Human Review Rate</h3>
                            <h2>8.2%</h2>
                        </div>
                    </div>
                </section>

                {/* Model configuration */}
                <section className="admin-section model-section">
                    <div>
                        <h2>AI Model Configuration</h2>
                        <p>Select the Gemini model used for invoice processing.</p>
                    </div>

                    <div className="model-control">
                        <select
                            value={selectedModel}
                            onChange={(e) => setSelectedModel(e.target.value)}
                        >
                            <option value="gemini-2.5-flash">
                                Gemini 2.5 Flash
                            </option>

                            <option value="gemini-2.5-flash-lite">
                                Gemini 2.5 Flash Lite
                            </option>

                            <option value="gemini-2.5-pro">
                                Gemini 2.5 Pro
                            </option>
                        </select>

                        <p>Selected model: {selectedModel}</p>
                    </div>
                </section>

                {/* User management */}
                <section className="admin-section">
                    <h2>User Management</h2>

                    <div className="admin-table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Name</th>
                                    <th>Email</th>
                                    <th>Role</th>
                                </tr>
                            </thead>

                            <tbody>
                                {users.map((user) => (
                                    <tr key={user.email}>
                                        <td>{user.name}</td>
                                        <td>{user.email}</td>
                                        <td>
                                            <span className="role-label">
                                                {user.role}
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </section>

            </main>
        </div>
    );
}

export default Admin;
