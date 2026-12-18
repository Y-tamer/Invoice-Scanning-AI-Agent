

import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/login";
import Register from "./pages/register";
import Dashboard from "./pages/dashboard";
import Invoices from "./pages/invoices";
import Admin from "./pages/admin";


function ProtectedRoute({ children }: { children: React.ReactNode }) {
    const token = localStorage.getItem("access_token");

    return token ? children : <Navigate to="/login" replace />;
}


function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<Navigate to="/login" replace />} />

                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />

                <Route
                    path="/dashboard"
                    element={<ProtectedRoute><Dashboard /></ProtectedRoute>}
                />

                <Route
                    path="/invoices"
                    element={<ProtectedRoute><Invoices /></ProtectedRoute>}
                />

                <Route
                    path="/admin"
                    element={<ProtectedRoute><Admin /></ProtectedRoute>}
                />
            </Routes>
        </BrowserRouter>
    );
}

export default App;
