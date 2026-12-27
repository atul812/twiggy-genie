export function speak(text: string) {
  if ('speechSynthesis' in window) {
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'en-IN';
    speechSynthesis.speak(utterance);
  }
}
export function listen(set: (s: string) => void, notify: (s: string) => void, state?: (active: boolean) => void): (() => void) | undefined {
  const Voice = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  if (!Voice) {
    notify('Voice input unavailable. Type your request instead.');
    return undefined;
  }
  const voice = new Voice();
  voice.lang = 'en-IN';
  voice.interimResults = true;
  voice.continuous = false;
  voice.onstart = () => state?.(true);
  voice.onresult = (e: any) => {
    let transcript = '';
    for (let i = 0; i < e.results.length; i++) transcript += e.results[i][0].transcript;
    set(transcript.trim());
  };
  voice.onerror = (e: any) => {
    state?.(false);
    notify(e?.error === 'not-allowed' ? 'Microphone permission was denied.' : "Couldn't hear you. Check microphone access.");
  };
  voice.onend = () => state?.(false);
  try {
    voice.start();
  } catch {
    state?.(false);
    notify('Microphone access is unavailable. Type your request instead.');
    return undefined;
  }
  notify('Listening…');
  return () => {
    voice.stop();
    state?.(false);
  };
}
