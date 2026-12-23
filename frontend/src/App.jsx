import React, { useEffect, useState } from "react";
import { request } from "./api/client.js";
export default function App() {
  const [status, setStatus] = useState("checking");
  useEffect(() => { request("/api/health").then(r => setStatus(r.status)).catch(() => setStatus("offline")); }, []);
  return <main><h1>MAYDAY</h1><p>Backend: {status}</p></main>;
}
