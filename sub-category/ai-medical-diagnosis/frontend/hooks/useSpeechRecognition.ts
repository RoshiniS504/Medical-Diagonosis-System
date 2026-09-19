"use client";

import { useCallback, useRef, useState } from "react";

/**
 * Thin wrapper around the browser's Web Speech API (master prompt §13):
 *
 *   Voice → Speech-to-text → user confirmation → symptom structuring
 *
 * This hook only ever produces a transcript for the caller to display in an
 * editable field — it never submits anything on its own. "Never silently
 * submit inaccurate speech recognition" (§13) is enforced by the caller
 * (frontend/app/symptoms/page.tsx), not here.
 */
export function useSpeechRecognition() {
  const [isListening, setIsListening] = useState(false);
  const [isSupported] = useState(
    () => typeof window !== "undefined" && Boolean(window.SpeechRecognition ?? window.webkitSpeechRecognition),
  );
  const recognitionRef = useRef<InstanceType<NonNullable<typeof window.SpeechRecognition>> | null>(null);

  const start = useCallback((onTranscript: (text: string) => void) => {
    if (typeof window === "undefined") return;
    const SpeechRecognitionCtor = window.SpeechRecognition ?? window.webkitSpeechRecognition;
    if (!SpeechRecognitionCtor) return;

    const recognition = new SpeechRecognitionCtor();
    recognition.lang = "en-US";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
      const chunks: string[] = [];
      for (let i = 0; i < event.results.length; i += 1) {
        chunks.push(event.results[i][0].transcript);
      }
      onTranscript(chunks.join(" "));
    };
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    setIsListening(true);
    recognition.start();
  }, []);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  return { isSupported, isListening, start, stop };
}
