export function speak(text: string) {
  if ('speechSynthesis' in window) {
    speechSynthesis.cancel();
    speechSynthesis.speak(new SpeechSynthesisUtterance(text));
  }
}
export function listen(set: (s: string) => void, notify: (s: string) => void) {
  const Voice = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  if (!Voice) return notify('Voice input unavailable. Type your request instead.');
  const voice = new Voice();
  voice.lang = 'en-IN';
  voice.onresult = (e: any) => set(e.results[0][0].transcript);
  voice.onerror = () => notify("Couldn't hear you. Check microphone access.");
  voice.start();
  notify('Listening…');
}
