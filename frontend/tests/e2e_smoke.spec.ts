import { projectNormalizedBoxToContainer } from "../src/lib/sse_client";

const [x1, y1, x2, y2] = projectNormalizedBoxToContainer([100, 200, 500, 600], 500, 500);
if (y1 !== 50 || x1 !== 100 || y2 !== 250 || x2 !== 300) {
  throw new Error(`Unexpected projection: [${y1}, ${x1}, ${y2}, ${x2}]`);
}
console.log("Responsive coordinate projection verified:", [y1, x1, y2, x2]);
