/** Chart look as colour-role / token names, resolved per theme by features/charts/chartLook.ts. */
export const charts = {
  fontFamily: "body",
  fontSize: "xs",
  text: "textMuted",
  title: "text",
  axisLine: "borderStrong",
  splitLine: "border",
  tooltipBg: "surfaceRaised",
  tooltipText: "text",
  tooltipBorder: "border",
  /** Probability bars: the predicted class vs the others. */
  predictedClass: "primary",
  otherClass: "neutralSubtle",
  /** Window-importance bars. */
  windowBar: "accent",
  /** Heatmap / importance colour ramp comes from palette.importance. */
} as const;
