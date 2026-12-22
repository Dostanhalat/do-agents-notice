// Reads one JSON text per line and prints what a JavaScript program would hold.
const lines = require("fs").readFileSync(0, "utf8").split("\n").filter(Boolean);
for (const l of lines) {
  try { console.log(JSON.stringify(JSON.parse(JSON.parse(l)))); } catch (e) { console.log("ERROR"); }
}
