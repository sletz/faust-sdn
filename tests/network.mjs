// The network that the plan of the page draws (web/network.js) against that of SDNReverb, for the rooms written by tests/network.cpp.
//   node tests/network.mjs rooms.json
import fs from "node:fs";
import { network } from "../web/network.js";

let rooms = 0, wrong = 0, worst = 0;
for (const line of fs.readFileSync(process.argv[2], "utf8").trim().split("\n")) {
  const { controls, nodes, links } = JSON.parse(line);
  const ours = network((name) => { if (!(name in controls)) throw new Error(`no control ${name}`); return controls[name]; });
  rooms += 1;
  if (ours.nodes.length !== nodes.length || ours.links.length !== links || nodes.some(([, , s], i) => s !== ours.nodes[i].surface)) { wrong += 1; continue; }
  nodes.forEach(([x, y], i) => { worst = Math.max(worst, Math.abs(x - ours.nodes[i].x), Math.abs(y - ours.nodes[i].y)); });
}
console.log(`network of the page: ${rooms} rooms, ${wrong} with other nodes or links, places within ${worst.toPrecision(2)} m`);
process.exit(rooms && !wrong && worst < 1e-6 ? 0 : 1);
