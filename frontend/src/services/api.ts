export async function api(path: string, body?: unknown, method = body ? 'POST' : 'GET') {
  const response = await fetch('/api/' + path, {
    method,
    headers: {
      'Content-Type': 'application/json'
    },
    body: body ? JSON.stringify(body) : undefined
  });
  const data = await response.json();
  if (!response.ok || data.ok === false) throw Error(data.message || data.detail?.[0]?.msg || data.detail || 'Please try again');
  return data;
}
export async function send(text: string, id: string | undefined, onEvent: (event: any) => void) {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      text,
      conversation_id: id
    })
  });
  if (!response.ok || !response.body) throw Error("Couldn't open chat");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = '';
  for (;;) {
    const {
      value,
      done
    } = await reader.read();
    if (done) break;
    pending += value;
    const lines = pending.split('\n\n');
    pending = lines.pop()!;
    for (const line of lines) if (line.startsWith('data: ')) onEvent(JSON.parse(line.slice(6)));
  }
}
