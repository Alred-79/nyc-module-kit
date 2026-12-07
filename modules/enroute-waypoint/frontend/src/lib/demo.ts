/** Captions for the presentation's day-in-the-life walk. All data in it is simulated. */
export type DemoStep = { n: number; title: string; say: string };

export const DEMO_SCRIPT: DemoStep[] = [
  { n: 1, title: "Plan a walk.", say: "A student heads from Union Square to Tompkins Square Park." },
  { n: 2, title: "Ask.", say: "\"Independent Thai, good inspection grade, under 5 minutes extra.\"" },
  { n: 3, title: "Approve.", say: "Nothing changes until the walker says yes to the stop." },
  { n: 4, title: "See.", say: "One photo, help tied to the next verified step." },
  { n: 5, title: "Discover.", say: "Opt in, walk 200 m, get one quiet suggestion." },
];
