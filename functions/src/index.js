const { onCall, HttpsError } = require("firebase-functions/v2/https");
const { onObjectFinalized } = require("firebase-functions/v2/storage");
const logger = require("firebase-functions/logger");
const admin = require("firebase-admin");
const { GoogleGenerativeAI } = require("@google/generative-ai");

admin.initializeApp();

const db = admin.firestore();
const storage = admin.storage();
const gemini = process.env.GEMINI_API_KEY
  ? new GoogleGenerativeAI(process.env.GEMINI_API_KEY)
  : null;

async function fetchJson(url, init = {}) {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init.headers || {})
    }
  });

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status} ${response.statusText}`);
  }

  return response.json();
}

async function analyzeUploadedCsv(backendUrl, fileName, buffer) {
  const formData = new FormData();
  formData.append("file", new Blob([buffer], { type: "text/csv" }), fileName);

  const uploadResponse = await fetch(`${backendUrl}/api/dataset/upload`, {
    method: "POST",
    body: formData
  });

  if (!uploadResponse.ok) {
    throw new Error(`Dataset upload failed: ${uploadResponse.status} ${uploadResponse.statusText}`);
  }

  const overview = await fetchJson(`${backendUrl}/api/overview`, { method: "GET" });
  const metrics = await fetchJson(`${backendUrl}/api/fairness-metrics?protected_attr=race`, { method: "GET" });
  const alerts = await fetchJson(`${backendUrl}/api/alerts`, { method: "GET" });
  const remediation = await fetchJson(`${backendUrl}/api/remediation`, { method: "GET" });
  await fetchJson(`${backendUrl}/api/dataset/reset`, { method: "POST" });

  return { overview, metrics, alerts, remediation };
}

exports.runSimulator = onCall({ cors: true }, async (request) => {
  const backendUrl = process.env.FAIRNESS_BACKEND_URL;
  if (!backendUrl) {
    throw new HttpsError("failed-precondition", "FAIRNESS_BACKEND_URL is not configured.");
  }

  const payload = {
    threshold_adjustment: request.data.thresholdAdjustment ?? 0,
    reweighting_strength: request.data.reweightingStrength ?? 0,
    calibration_strength: request.data.calibrationStrength ?? 0,
    remove_features: request.data.removeFeatures ?? [],
    protected_attribute: request.data.protectedAttribute ?? "race"
  };

  const result = await fetchJson(`${backendUrl}/api/simulator`, {
    method: "POST",
    body: JSON.stringify(payload)
  });

  return {
    originalApprovalRates: result.original_approval_rates,
    simulatedApprovalRates: result.simulated_approval_rates,
    originalDisparateImpact: result.original_disparate_impact,
    simulatedDisparateImpact: result.simulated_disparate_impact,
    originalEqualOpportunityGap: result.original_eo_gap,
    simulatedEqualOpportunityGap: result.simulated_eo_gap,
    originalCalibrationGap: result.original_cal_gap,
    simulatedCalibrationGap: result.simulated_cal_gap,
    overallApprovalChange: result.overall_approval_change,
    accuracyImpact: result.accuracy_impact
  };
});

exports.startServer = onCall({ cors: true }, async (request) => {
  try {
    const projectId = process.env.GOOGLE_CLOUD_PROJECT || 'fairlens-494713';
    const region = 'us-central1';
    const serviceName = 'fairsight-backend';

    const accessToken = await admin.credential.getAccessToken();

    const url = `https://run.googleapis.com/v1/projects/${projectId}/locations/${region}/services/${serviceName}:start`;

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${accessToken.access_token}`,
        'Content-Type': 'application/json'
      }
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new HttpsError('internal', `Failed to start server: ${response.status} ${errorText}`);
    }

    const result = await response.json();
    return { success: true, message: 'Server started successfully', data: result };
  } catch (error) {
    logger.error('Error starting server:', error);
    throw new HttpsError('internal', 'Failed to start server');
  }
});

exports.geminiExplain = onCall({ cors: true }, async (request) => {
  if (!gemini) {
    throw new HttpsError("failed-precondition", "GEMINI_API_KEY is not configured.");
  }

  const question = request.data.question;
  if (!question) {
    throw new HttpsError("invalid-argument", "question is required");
  }

  const analysesSnapshot = await db.collection("analyses").orderBy("createdAt", "desc").limit(1).get();
  const latest = analysesSnapshot.empty ? {} : analysesSnapshot.docs[0].data();
  const model = gemini.getGenerativeModel({ model: "gemini-1.5-flash" });

  const prompt = `
You are the FairSight explainability assistant.
Use this analysis context:
${JSON.stringify(latest, null, 2)}

Answer this user question in plain language:
${question}
`;

  const result = await model.generateContent(prompt);
  return { answer: result.response.text() };
});

exports.processDatasetUpload = onObjectFinalized(
  {
    bucket: `${process.env.GOOGLE_CLOUD_PROJECT}.firebasestorage.app`,
    region: "us-central1"
  },
  async (event) => {
    const filePath = event.data.name || "";
    if (!filePath.startsWith("uploads/") || !filePath.endsWith(".csv")) {
      return;
    }

    const backendUrl = process.env.FAIRNESS_BACKEND_URL;
    if (!backendUrl) {
      logger.error("FAIRNESS_BACKEND_URL missing");
      return;
    }

    const [_, orgId, fileName] = filePath.split("/");
    const file = storage.bucket(event.data.bucket).file(filePath);
    const [buffer] = await file.download();
    const csvText = buffer.toString("utf8");

    const {
      overview: analysis,
      metrics,
      alerts: alertsResponse,
      remediation
    } = await analyzeUploadedCsv(backendUrl, fileName, buffer);

    const analysisRef = await db.collection("analyses").add({
      orgId,
      fileName,
      rawPreview: csvText.slice(0, 4000),
      overallFairnessScore: analysis.overall_fairness_score,
      disparateImpactRatio: analysis.disparate_impact_ratio,
      groupsAnalyzed: analysis.groups_analyzed,
      flaggedFeatures: analysis.flagged_features,
      approvalRates: analysis.approval_rates,
      fairnessScores: analysis.fairness_scores.map((score) => ({
        metric: score.metric,
        score: score.score
      })),
      heatmap: analysis.heatmap,
      protectedAttribute: metrics.protected_attribute,
      equalOpportunityGap: metrics.equal_opportunity_gap,
      calibrationGap: metrics.calibration_gap,
      groupDetails: metrics.group_details,
      scatterData: metrics.scatter_data,
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
      createdByUid: event.data.metadata?.uploadedByUid || ""
    });

    const alertWrites = alertsResponse.alerts.map((alert) =>
      db.collection("alerts").add({
        orgId,
        analysisId: analysisRef.id,
        createdAt: admin.firestore.FieldValue.serverTimestamp(),
        createdByUid: event.data.metadata?.uploadedByUid || "",
        title: alert.title,
        severity: alert.severity,
        description: alert.description,
        affectedFeatures: alert.affected_features,
        recommendation: alert.recommendation
      })
    );

    const remediationWrites = remediation.interventions.map((item) =>
      db.collection("remediations").add({
        orgId,
        analysisId: analysisRef.id,
        createdAt: admin.firestore.FieldValue.serverTimestamp(),
        createdByUid: event.data.metadata?.uploadedByUid || "",
        title: item.title,
        description: item.description,
        type: item.type,
        expectedDiImprovement: item.expected_di_improvement,
        expectedEoImprovement: item.expected_eo_improvement,
        expectedCalImprovement: item.expected_cal_improvement
      })
    );

    if (gemini) {
      const model = gemini.getGenerativeModel({ model: "gemini-1.5-flash" });
      const recommendationPrompt = `
Generate concise remediation recommendations for this fairness analysis.
Overview: ${JSON.stringify(analysis)}
Metrics: ${JSON.stringify(metrics)}
Alerts: ${JSON.stringify(alertsResponse.alerts.slice(0, 5))}
`;
      const recommendationResult = await model.generateContent(recommendationPrompt);
      await db.collection("remediations").add({
        orgId,
        analysisId: analysisRef.id,
        createdAt: admin.firestore.FieldValue.serverTimestamp(),
        createdByUid: event.data.metadata?.uploadedByUid || "",
        title: "Gemini recommendation summary",
        description: recommendationResult.response.text(),
        type: "gemini_summary",
        expectedDiImprovement: null,
        expectedEoImprovement: null,
        expectedCalImprovement: null
      });
    }

    await Promise.all([...alertWrites, ...remediationWrites]);

    await db.collection("auditLogs").add({
      orgId,
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
      createdByUid: event.data.metadata?.uploadedByUid || "",
      eventType: "dataset_processed",
      targetId: analysisRef.id,
      message: `Processed uploaded dataset ${fileName}`
    });
  }
);
