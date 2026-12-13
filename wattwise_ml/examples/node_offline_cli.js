// WattWise: calling the ML WITHOUT the HTTP service (no server, no internet).
// Useful if the team doesn't want to host a separate Python service.
// Node runs cli.py and reads the JSON it prints. Slower per call (~3-8 s, it loads the
// models every time), so the HTTP service is better for the live demo.
//
//   node node_offline_cli.js
// TODO(backend): set PYTHON to the venv python, e.g. "../venv/bin/python" (Mac) or "..\\venv\\Scripts\\python.exe" (Windows)

const { execFile } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const PYTHON = process.env.PYTHON || "python";
const ML_DIR = path.join(__dirname, "..");

function wattwise(mode, request) {
  return new Promise((resolve, reject) => {
    const tmp = path.join(os.tmpdir(), `ww_${Date.now()}.json`);
    fs.writeFileSync(tmp, JSON.stringify(request));
    execFile(PYTHON, ["cli.py", mode, "--json", tmp], { cwd: ML_DIR }, (err, stdout, stderr) => {
      fs.unlinkSync(tmp);
      if (err) return reject(new Error(stderr || err.message));
      resolve(JSON.parse(stdout));
    });
  });
}

(async () => {
  const out = await wattwise("daily", { daily_kwh: [9.1, 8.7, 10.2, 9.8, 11.0, 10.5, 9.9], home_type: "2bhk" });
  console.log("next 30 days:", out.forecast.next_30_days, "\ntip:", out.recommendation.title);
})();
