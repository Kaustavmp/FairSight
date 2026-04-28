import Papa from "papaparse";
import { getDownloadURL, ref, uploadBytes } from "firebase/storage";
import { useState } from "react";
import { storage } from "../lib/firebase";
import { useAuth } from "../contexts/AuthContext";

export default function UploadPage() {
  const { user } = useAuth();
  const [preview, setPreview] = useState([]);
  const [columns, setColumns] = useState([]);
  const [status, setStatus] = useState("");

  const handleFile = async (file) => {
    setStatus("Uploading...");

    Papa.parse(file, {
      header: true,
      preview: 5,
      complete: async (results) => {
        setPreview(results.data);
        setColumns(results.meta.fields || []);
      }
    });

    const orgId = "demo-org";
    const objectRef = ref(storage, `uploads/${orgId}/${Date.now()}-${file.name}`);
    await uploadBytes(objectRef, file, {
      contentType: file.type || "text/csv",
      customMetadata: {
        uploadedByUid: user?.uid || "",
        orgId
      }
    });

    await getDownloadURL(objectRef);
    setStatus("Upload complete. Analysis trigger queued.");
  };

  return (
    <div className="page-grid">
      <section className="panel">
        <h2>Dataset upload</h2>
        <input type="file" accept=".csv" onChange={(e) => handleFile(e.target.files[0])} />
        <p className="muted">{status}</p>
        <div className="list">
          {columns.map((column) => (
            <div key={column} className="list-row">
              <span>{column}</span>
              <span>
                {["race", "gender", "age", "disability"].includes(column) ? "Protected attribute" : "Feature"}
              </span>
            </div>
          ))}
        </div>
      </section>
      <section className="panel">
        <h3>Preview</h3>
        <pre className="code-block">{JSON.stringify(preview, null, 2)}</pre>
      </section>
    </div>
  );
}

