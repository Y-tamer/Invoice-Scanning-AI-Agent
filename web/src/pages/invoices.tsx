
import { useCallback, useEffect, useRef, useState } from "react";
import type { ChangeEvent } from "react";
import { Link } from "react-router-dom";

import api from "../Services/api";
import "./invoices.css";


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
    currency: string | null;
    total_amount: number | string | null;
}


function getStatusLabel(status: string): string {
    const labels: Record<string, string> = {
        pending: "Pending",
        processing: "Processing",
        approved: "Approved",
        needs_review: "Needs Review",
        failed: "Failed",
    };

    return labels[status] || status;
}


function formatDate(date: string | null): string {
    if (!date) return "—";

    const parsedDate = new Date(date);

    if (isNaN(parsedDate.getTime())) return "—";

    return parsedDate.toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
}


function formatAmount(
    amount: number | string | null,
    currency: string | null
): string {
    if (amount === null || amount === undefined) return "—";

    const numericAmount = Number(amount);

    if (!Number.isFinite(numericAmount)) return "—";

    const formattedAmount = numericAmount.toLocaleString("en-US");

    return currency
        ? `${formattedAmount} ${currency}`
        : formattedAmount;
}


function Invoices() {
    const [documents, setDocuments] = useState<Document[]>([]);
    const [invoices, setInvoices] = useState<Invoice[]>([]);

    const [search, setSearch] = useState("");
    const [filter, setFilter] = useState("All");

    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);

    const [message, setMessage] = useState("");
    const [error, setError] = useState("");

    const fileInputRef = useRef<HTMLInputElement>(null);


    // Fetch real documents and invoices from the backend
    const loadData = useCallback(async () => {
        try {
            const [documentsResponse, invoicesResponse] =
                await Promise.all([
                    api.get<Document[]>("/documents/"),
                    api.get<Invoice[]>("/invoices/"),
                ]);

            setDocuments(documentsResponse.data);
            setInvoices(invoicesResponse.data);

            setError("");
        } catch (err: any) {
            setError(
                err.response?.data?.detail ||
                "Failed to load invoices."
            );
        } finally {
            setLoading(false);
        }
    }, []);


    // Load data when the page opens
    useEffect(() => {
        loadData();
    }, [loadData]);


    // Upload a new invoice
    const handleUpload = async (
        event: ChangeEvent<HTMLInputElement>
    ) => {
        const file = event.target.files?.[0];

        if (!file) return;

        setUploading(true);
        setMessage("");
        setError("");

        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await api.post<Document>(
                "/documents/",
                formData
            );

            setMessage(
                `Successfully processed ${response.data.filename}`
            );

            // Refresh the table after uploading
            await loadData();

        } catch (err: any) {
            setError(
                err.response?.data?.detail ||
                "Failed to upload invoice."
            );
        } finally {
            setUploading(false);

            // Allow selecting the same file again
            event.target.value = "";
        }
    };


    // Match each document with its extracted invoice
    const invoiceRows = documents.map((document) => {
        const invoice = invoices.find(
            (item) => item.document_id === document.id
        );

        return {
            document,
            invoice,
            number: invoice?.invoice_number || document.filename,
            supplier: invoice?.supplier_name || "—",
            date: formatDate(
                invoice?.invoice_date || document.created_at
            ),
            amount: formatAmount(
                invoice?.total_amount ?? null,
                invoice?.currency ?? null
            ),
            status: document.status,
        };
    });


    // Search and filter actual database records
    const filteredInvoices = invoiceRows.filter((invoice) => {
        const searchTerm = search.toLowerCase();

        const matchesSearch =
            invoice.number.toLowerCase().includes(searchTerm) ||
            invoice.supplier.toLowerCase().includes(searchTerm) ||
            invoice.document.filename.toLowerCase().includes(searchTerm);

        const matchesFilter =
            filter === "All" || invoice.status === filter;

        return matchesSearch && matchesFilter;
    });


    return (
        <div className="dashboard-container">

            <aside className="dashboard-sidebar">
                <h2 className="brand-lockup"><img src="/favicon.svg" alt="" />Invoice Intelligence</h2>

                <nav>
                    <Link to="/dashboard">Dashboard</Link>
                    <Link to="/invoices" className="active">
                        Invoices
                    </Link>
                    <Link to="/login">Logout</Link>
                </nav>
            </aside>


            <main className="dashboard-main">

                <header className="invoices-header">
                    <div>
                        <h1>Invoices</h1>
                        <p>Manage and track all your invoices.</p>
                    </div>

                    <div>
                        <input
                            type="file"
                            ref={fileInputRef}
                            accept=".pdf,.png,.jpg,.jpeg"
                            onChange={handleUpload}
                            hidden
                        />

                        <button
                            className="upload-button"
                            onClick={() => fileInputRef.current?.click()}
                            disabled={uploading}
                        >
                            {uploading
                                ? "Processing..."
                                : "+ Upload Invoice"}
                        </button>
                    </div>
                </header>


                {message && (
                    <p>{message}</p>
                )}

                {error && (
                    <p style={{ color: "red" }}>{error}</p>
                )}


                <section className="invoice-controls">

                    <input
                        type="text"
                        placeholder="Search by invoice number or supplier..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                    />

                    <select
                        value={filter}
                        onChange={(e) => setFilter(e.target.value)}
                    >
                        <option value="All">All Statuses</option>
                        <option value="pending">Pending</option>
                        <option value="processing">Processing</option>
                        <option value="approved">Approved</option>
                        <option value="needs_review">Needs Review</option>
                        <option value="failed">Failed</option>
                    </select>

                </section>


                <section className="invoice-table-container">

                    <table>
                        <thead>
                            <tr>
                                <th>Invoice Number</th>
                                <th>Supplier</th>
                                <th>Date</th>
                                <th>Total Amount</th>
                                <th>Status</th>
                            </tr>
                        </thead>

                        <tbody>

                            {loading ? (
                                <tr>
                                    <td colSpan={5} className="empty-message">
                                        Loading invoices...
                                    </td>
                                </tr>
                            ) : filteredInvoices.map((invoice) => (

                                <tr key={invoice.document.id}>
                                    <td>{invoice.number}</td>
                                    <td>{invoice.supplier}</td>
                                    <td>{invoice.date}</td>
                                    <td>{invoice.amount}</td>

                                    <td>
                                        <span
                                            className={`status ${invoice.status.replace("_", "-")}`}
                                        >
                                            {getStatusLabel(invoice.status)}
                                        </span>
                                    </td>
                                </tr>

                            ))}

                            {!loading && filteredInvoices.length === 0 && (
                                <tr>
                                    <td
                                        colSpan={5}
                                        className="empty-message"
                                    >
                                        No invoices found.
                                    </td>
                                </tr>
                            )}

                        </tbody>
                    </table>

                </section>

            </main>

        </div>
    );
}

export default Invoices;
