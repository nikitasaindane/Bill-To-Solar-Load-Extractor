const processBtn = document.getElementById("processBtn");
const billFile = document.getElementById("billFile");
const classifierEl = document.getElementById("classifier");
const fieldsEl = document.getElementById("fields");
const outputEl = document.getElementById("output");

processBtn.addEventListener("click", async () => {
  if (!billFile.files.length) {
    outputEl.textContent = "Select a bill file first.";
    outputEl.className = "result-card error";
    return;
  }

  classifierEl.textContent = "Processing...";
  fieldsEl.textContent = "Processing...";
  outputEl.textContent = "Generating workbook...";
  outputEl.className = "result-card";

  const formData = new FormData();
  formData.append("bill", billFile.files[0]);

  const response = await fetch("/api/process", {
    method: "POST",
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    classifierEl.textContent = "Failed";
    fieldsEl.textContent = JSON.stringify(data, null, 2);
    outputEl.textContent = data.error || "Request failed";
    outputEl.className = "result-card error";
    return;
  }

  classifierEl.innerHTML = `
    <strong>${data.billType.label}</strong>
    <span>confidence: ${data.billType.confidence}</span>
    <span>keyword score: ${data.billType.score}</span>
  `;
  fieldsEl.textContent = JSON.stringify(data.extracted, null, 2);
  outputEl.innerHTML = `
    <span>Template: ${data.templateUsed}</span>
    <a href="${data.downloadUrl}">${data.outputFile}</a>
  `;
  outputEl.className = "result-card success";
});
