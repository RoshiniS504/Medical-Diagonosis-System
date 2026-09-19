/**
 * Mirrors docs/13-privacy.md "Notice text (v1.1)". Keep both in sync: the
 * backend (app/core/config.py CURRENT_CONSENT_NOTICE_VERSION) rejects any
 * registration whose consent.notice_version doesn't match this value.
 */
export const CURRENT_CONSENT_NOTICE_VERSION = "1.1";

export interface PrivacyNoticeSection {
  title: string;
  body: string;
}

export const PRIVACY_NOTICE_SECTIONS: PrivacyNoticeSection[] = [
  {
    title: "Purpose of data collection",
    body: "This system collects the symptoms, laboratory results, and conversation you provide to generate an AI-assisted, decision-support prediction, its explanation, and a visit history/PDF report you can share with a healthcare professional.",
  },
  {
    title: "AI decision-support disclaimer",
    body: "Predictions are produced by a machine learning model trained on a public research dataset. They are estimates, not diagnoses, and are always shown with a probability and confidence level rather than a certainty claim.",
  },
  {
    title: "Data storage",
    body: "Your data is stored in a database associated with your account and is not shared with other users.",
  },
  {
    title: "Third-party processing",
    body: "When you use the conversational assistant, your current visit's data (symptoms, tests, results, prediction, confidence, risk, and explanation) is sent to Anthropic's Claude API to generate a response, along with a brief summary of your own most recent other visits, if any (outcome only, never raw detail). No other patient's data is ever included.",
  },
  {
    title: "Security",
    body: "Passwords are hashed (never stored in plain text); access to your data requires your authenticated session; all requests are authorization-checked server-side.",
  },
  {
    title: "System limitations",
    body: "This system does not analyze medical images, does not prescribe medication, cannot detect every medical emergency, and has not undergone clinical validation.",
  },
  {
    title: "Professional care",
    body: "This system does not replace a qualified healthcare professional. If you are experiencing a medical emergency, seek immediate emergency care.",
  },
];
