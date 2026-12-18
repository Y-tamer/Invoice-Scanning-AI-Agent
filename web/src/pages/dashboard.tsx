
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    PieChart,
    Pie,
    Cell,
    Legend
} from "recharts";

import api from "../Services/api";
import "./dashboard.css";

interface Document {
    id: number;
    filename: string;
    file_type: string;
    status: string;
    created_at: string | null;
}

interface Invoice {
    id: number;
    document_id: number;
    invoice_number: string | null;
    supplier_name: string | null;
    invoice_date: string | null;
    due_date: string | null;
    currency: string | null;
    subtotal: number | string | null;
    tax_amount: number | string | null;
    total_amount: number | string | null;
}

interface Analytics {
    total_invoices: number;
    currency_totals: {
        currency: string;
        total_amount: string;
    }[];
    monthly_totals: {
        month: string;
        currency: string;
        total_amount: string;
    }[];
}

const STATUS_COLORS: Record<string, string> = {
    Approved: "#16a36a",
    "Needs Review": "#e6a23c",
    Failed: "#dc4545",
    Pending: "#3976dc",
    Processing: "#3976dc"
};

function Dashboard() {
    const [documents, setDocuments] = useState<Document[]>([]);
    const [invoices, setInvoices] = useState<Invoice[]>([]);
    const [analytics, setAnalytics] = useState<Analytics | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    const navigate = useNavigate();

    useEffect(() => {
        const fetchDashboardData = async () => {
            try {
                const [
                    documentsResponse,
                    invoicesResponse,
                    analyticsResponse
                ] = await Promise.all([
                    api.get<Document[]>("/documents/"),
                    api.get<Invoice[]>("/invoices/"),
                    api.get<Analytics>("/analytics/overview")
                ]);

                setDocuments(documentsResponse.data);
                setInvoices(invoicesResponse.data);
                setAnalytics(analyticsResponse.data);

            } catch (err: any) {
                setError(
                    err.response?.data?.detail ||
                    "Failed to load dashboard data."
                );
            } finally {
                setLoading(false);
            }
        };

        fetchDashboardData();
    }, []);

    const approvedCount = documents.filter(
        (doc) => doc.status === "approved"
    ).length;

    const reviewCount = documents.filter(
        (doc) => doc.status === "needs_review"
    ).length;

    const failedCount = documents.filter(
        (doc) => doc.status === "failed"
    ).length;

    const statistics = [
        {
            title: "Total Invoices",
            value: documents.length,
            description: "All uploaded documents"
        },
        {
            title: "Approved",
            value: approvedCount,
            description: "Successfully processed"
        },
        {
            title: "Needs Review",
            value: reviewCount,
            description: "Waiting for human review"
        },
        {
            title: "Failed",
            value: failedCount,
            description: "Processing unsuccessful"
        }
    ];

    // Match each invoice with its document
    const recentInvoices = invoices
        .map((invoice) => {
            const document = documents.find(
                (doc) => doc.id === invoice.document_id
            );

            return { ...invoice, document };
        })
        .filter((invoice) => invoice.document !== undefined)
        .sort((a, b) => {
            const dateA = a.document?.created_at
                ? new Date(a.document.created_at).getTime()
                : 0;

            const dateB = b.document?.created_at
                ? new Date(b.document.created_at).getTime()
                : 0;

            return dateB - dateA;
        })
        .slice(0, 5);

    const formatDate = (date: string | null) => {
        if (!date) return "—";

        return new Date(date).toLocaleDateString();
    };

    const formatAmount = (
        amount: number | string | null,
        currency: string | null
    ) => {
        if (amount === null) return "—";

        const formattedAmount = Number(amount).toLocaleString(
            undefined,
            { maximumFractionDigits: 2 }
        );

        return `${formattedAmount} ${currency || ""}`;
    };

    // Prepare data for the invoice status chart
    const statusData = [
        { name: "Approved", value: approvedCount },
        { name: "Needs Review", value: reviewCount },
        { name: "Failed", value: failedCount },
        {
            name: "Pending",
            value: documents.filter(
                (doc) => doc.status === "pending"
            ).length
        },
        {
            name: "Processing",
            value: documents.filter(
                (doc) => doc.status === "processing"
            ).length
        }
    ].filter((item) => item.value > 0);

    // Prepare monthly spending data
    const monthlyData = analytics?.monthly_totals.map((item) => ({
        month: item.month,
        currency: item.currency,
        amount: Number(item.total_amount)
    })) || [];

    const handleLogout = () => {
        localStorage.removeItem("access_token");
        navigate("/login");
    };

    return (
        <div className="dashboard-container">

            <aside className="dashboard-sidebar">
                <h2 className="brand-lockup">
                    <img src="/favicon.svg" alt="" />
                    Invoice Intelligence
                </h2>

                <nav>
                    <Link to="/dashboard" className="active">
                        Dashboard
                    </Link>

                    <Link to="/invoices">
                        Invoices
                    </Link>

                    <button onClick={handleLogout}>
                        Logout
                    </button>
                </nav>
            </aside>

            <main className="dashboard-main">

                <header className="dashboard-header">
                    <div>
                        <h1>Dashboard</h1>
                        <p>Welcome back! Here's your invoice overview.</p>
                    </div>

                    <span className="user-label">User Account</span>
                </header>

                {loading ? (
                    <p>Loading dashboard data...</p>
                ) : error ? (
                    <p>{error}</p>
                ) : (
                    <>
                        <section className="statistics-grid">
                            {statistics.map((statistic) => (
                                <div
                                    className="stat-card"
                                    key={statistic.title}
                                >
                                    <h3>{statistic.title}</h3>
                                    <h2>{statistic.value}</h2>
                                    <p>{statistic.description}</p>
                                </div>
                            ))}
                        </section>

                        <section className="analytics-grid">

                            <div className="analytics-card">
                                <h2>Monthly Invoice Spending</h2>
                                <p className="chart-description">
                                    Approved invoice value over time
                                </p>

                                {monthlyData.length === 0 ? (
                                    <p className="empty-message">
                                        No monthly data available.
                                    </p>
                                ) : (
                                    <ResponsiveContainer
                                        width="100%"
                                        height={300}
                                    >
                                        <BarChart data={monthlyData}>
                                            <CartesianGrid
                                                strokeDasharray="3 3"
                                                vertical={false}
                                            />
                                            <XAxis dataKey="month" />
                                            <YAxis />
                                            <Tooltip
                                                formatter={(value, _name, props) => [
                                                    `${Number(value).toLocaleString()} ${props.payload.currency}`,
                                                    "Invoice Value"
                                                ]}
                                            />
                                            <Bar
                                                dataKey="amount"
                                                fill="#3976dc"
                                                radius={[5, 5, 0, 0]}
                                            />
                                        </BarChart>
                                    </ResponsiveContainer>
                                )}
                            </div>

                            <div className="analytics-card">
                                <h2>Invoice Status</h2>
                                <p className="chart-description">
                                    Distribution of uploaded documents
                                </p>

                                {statusData.length === 0 ? (
                                    <p className="empty-message">
                                        No document data available.
                                    </p>
                                ) : (
                                    <ResponsiveContainer
                                        width="100%"
                                        height={300}
                                    >
                                        <PieChart>
                                            <Pie
                                                data={statusData}
                                                dataKey="value"
                                                nameKey="name"
                                                cx="50%"
                                                cy="50%"
                                                outerRadius={95}
                                                label
                                            >
                                                {statusData.map((entry) => (
                                                    <Cell
                                                        key={entry.name}
                                                        fill={
                                                            STATUS_COLORS[entry.name]
                                                        }
                                                    />
                                                ))}
                                            </Pie>
                                            <Tooltip />
                                            <Legend />
                                        </PieChart>
                                    </ResponsiveContainer>
                                )}
                            </div>

                        </section>

                        <section className="currency-section">
                            <h2>Total Invoice Value by Currency</h2>

                            <div className="currency-grid">
                                {analytics?.currency_totals.map((item) => (
                                    <div
                                        className="currency-card"
                                        key={item.currency}
                                    >
                                        <h3>{item.currency}</h3>
                                        <h2>
                                            {Number(
                                                item.total_amount
                                            ).toLocaleString(
                                                undefined,
                                                { maximumFractionDigits: 2 }
                                            )}
                                        </h2>
                                    </div>
                                ))}
                            </div>
                        </section>

                        <section className="recent-invoices">
                            <div className="section-header">
                                <h2>Recent Invoices</h2>
                                <Link to="/invoices">View All</Link>
                            </div>

                            <div className="table-container">
                                <table>
                                    <thead>
                                        <tr>
                                            <th>Invoice Number</th>
                                            <th>Supplier</th>
                                            <th>Date</th>
                                            <th>Amount</th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>

                                    <tbody>
                                        {recentInvoices.length === 0 ? (
                                            <tr>
                                                <td colSpan={5}>
                                                    No invoices found.
                                                </td>
                                            </tr>
                                        ) : (
                                            recentInvoices.map((invoice) => (
                                                <tr key={invoice.id}>
                                                    <td>
                                                        {invoice.invoice_number ||
                                                            invoice.document?.filename}
                                                    </td>

                                                    <td>
                                                        {invoice.supplier_name || "—"}
                                                    </td>

                                                    <td>
                                                        {formatDate(
                                                            invoice.invoice_date
                                                        )}
                                                    </td>

                                                    <td>
                                                        {formatAmount(
                                                            invoice.total_amount,
                                                            invoice.currency
                                                        )}
                                                    </td>

                                                    <td>
                                                        <span
                                                            className={`status ${invoice.document?.status
                                                                .toLowerCase()
                                                                .replace("_", "-")}`}
                                                        >
                                                            {invoice.document?.status
                                                                .replace("_", " ")}
                                                        </span>
                                                    </td>
                                                </tr>
                                            ))
                                        )}
                                    </tbody>
                                </table>
                            </div>
                        </section>
                    </>
                )}

            </main>
        </div>
    );
}

export default Dashboard;

