"use client";

import { useCallback, useRef, useState } from "react";

/**
 * Wraps the browser's MediaRecorder API to record a short voice sample
 * (multi-disease expansion Sub-phase C, condition_type=parkinsons). Only
 * ever produces a Blob for the caller to play back and upload — never
 * uploads anything itself, matching the same "confirm before submit"
 * discipline as the symptom voice-to-text flow (hooks/useSpeechRecognition.ts).
 */
export function useAudioRecorder() {
  const [isRecording, setIsRecording] = useState(false);
  const [isSupported] = useState(
    () =>
      typeof window !== "undefined" &&
      typeof window.MediaRecorder !== "undefined" &&
      Boolean(navigator.mediaDevices?.getUserMedia),
  );

  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);

  const start = useCallback(async () => {
    if (!isSupported) return;
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    streamRef.current = stream;

    const recorder = new MediaRecorder(stream);
    chunksRef.current = [];
    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunksRef.current.push(event.data);
    };
    recorderRef.current = recorder;
    recorder.start();
    setIsRecording(true);
  }, [isSupported]);

  const stop = useCallback((): Promise<Blob | null> => {
    return new Promise((resolve) => {
      const recorder = recorderRef.current;
      if (!recorder) {
        resolve(null);
        return;
      }
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        streamRef.current?.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        setIsRecording(false);
        resolve(blob);
      };
      recorder.stop();
    });
  }, []);

  return { isSupported, isRecording, start, stop };
}
