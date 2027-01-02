// Deterministic Analog/Digital Circuit Fault-Injection & 2-Channel Oscilloscope Engine (8 Contracts)
const CONTRACTS = [
  { id: 1, title: "C1 · 电源稳压跌落", nodes: ["VIN_12V", "R_SENSE", "REG_OUT", "CLK_OUT"], faultNode: "R_SENSE", faultType: "OPEN", budget: 3 },
  { id: 2, title: "C2 · 滤波电容短路", nodes: ["VIN_12V", "LPF_IN", "C_BYPASS", "AMP_OUT"], faultNode: "C_BYPASS", faultType: "SHORT_GND", budget: 3 },
  { id: 3, title: "C3 · 运放直流偏置漂移", nodes: ["SIG_IN", "AC_COUPLE", "OPAMP_OUT", "ADC_IN"], faultNode: "AC_COUPLE", faultType: "DC_OFFSET", budget: 3 },
  { id: 4, title: "C4 · 时钟分频器卡死高电平", nodes: ["XTAL_1M", "DIV_2", "DIV_4", "PWM_GATE"], faultNode: "DIV_2", faultType: "STUCK_HIGH", budget: 3 },
  { id: 5, title: "C5 · 阻尼电阻开路振铃", nodes: ["DRV_IN", "R_DAMP", "MOS_GATE", "LOAD_SW"], faultNode: "R_DAMP", faultType: "RINGING", budget: 4 },
  { id: 6, title: "C6 · 逻辑门卡死低电平", nodes: ["SENS_A", "SCHMITT", "AND_OUT", "RELAY"], faultNode: "AND_OUT", faultType: "STUCK_LOW", budget: 3 },
  { id: 7, title: "C7 · 二极管击穿半波失真", nodes: ["AC_SEC", "RECT_D1", "C_BULK", "DC_BUS"], faultNode: "RECT_D1", faultType: "HALF_CLIP", budget: 4 },
  { id: 8, title: "C8 · 复合级联高频噪声", nodes: ["REF_2V5", "DAC_OUT", "RC_FILT", "SERVO_CMD"], faultNode: "RC_FILT", faultType: "NOISE_HF", budget: 4 },
];

function sampleNodeWaveform(contract, nodeName, nSamples = 256, acCoupled = false) {
  const idx = contract.nodes.indexOf(nodeName);
  const fIdx = contract.nodes.indexOf(contract.faultNode);
  const affected = idx >= fIdx;
  const out = new Float32Array(nSamples);
  for (let i = 0; i < nSamples; i++) {
    const t = (i / nSamples) * 4 * Math.PI;
    // Healthy baseline waveform (clean 2-cycle sine or square)
    let v = (nodeName.includes("CLK") || nodeName.includes("DIV") || nodeName.includes("AND") || nodeName.includes("PWM"))
      ? (Math.sin(t * 2) >= 0 ? 3.3 : 0.0)
      : (2.5 + 1.5 * Math.sin(t));
    if (affected) {
      switch (contract.faultType) {
        case "OPEN": v = 0.05 * Math.sin(t * 17); break;
        case "SHORT_GND": v = 0.0; break;
        case "DC_OFFSET": v = 4.6 + 0.4 * Math.sin(t); break;
        case "STUCK_HIGH": v = 3.3; break;
        case "STUCK_LOW": v = 0.0; break;
        case "RINGING": v = 2.5 + 1.5 * Math.sin(t) + 0.9 * Math.sin(t * 9) * Math.exp(-((i % 64) / 18)); break;
        case "HALF_CLIP": v = Math.max(2.5, 2.5 + 1.5 * Math.sin(t)); break;
        case "NOISE_HF": v = 2.5 + 1.5 * Math.sin(t) + 0.8 * Math.sin(t * 23) * Math.cos(t * 7); break;
      }
    }
    out[i] = v;
  }
  if (acCoupled) {
    // True AC coupling: subtract DC mean (fixes virtual-oscilloscope visual-only gap!)
    let sum = 0; for (let i = 0; i < nSamples; i++) sum += out[i];
    const mean = sum / nSamples;
    for (let i = 0; i < nSamples; i++) out[i] -= mean;
  }
  return out;
}

function findRisingTrigger(buf, level = 0.0) {
  for (let i = 1; i < buf.length - 1; i++) {
    if (buf[i - 1] < level && buf[i] >= level) return i;
  }
  return 0;
}

if (typeof module !== 'undefined') module.exports = { CONTRACTS, sampleNodeWaveform, findRisingTrigger };
