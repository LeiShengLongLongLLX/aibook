// WeChat supplies ArrayBuffers, and one UTF-8 character may span multiple packets.
function utf8Decoder() {
  let pending = [];
  return (chunk, final = false) => {
    const bytes = pending.concat(Array.from(new Uint8Array(chunk || new ArrayBuffer(0))));
    let text = "";
    let offset = 0;
    while (offset < bytes.length) {
      const lead = bytes[offset];
      if (lead < 0x80) {
        text += String.fromCharCode(lead);
        offset += 1;
        continue;
      }
      const size = lead >= 0xc2 && lead <= 0xdf ? 2
        : lead >= 0xe0 && lead <= 0xef ? 3
        : lead >= 0xf0 && lead <= 0xf4 ? 4 : 0;
      if (size && offset + size > bytes.length && !final) break;
      if (!size || offset + size > bytes.length) {
        text += "\ufffd";
        offset += 1;
        continue;
      }
      let point = lead & (0x7f >> size);
      let valid = true;
      for (let index = 1; index < size; index += 1) {
        const next = bytes[offset + index];
        valid = valid && (next & 0xc0) === 0x80;
        point = (point << 6) | (next & 0x3f);
      }
      const minimum = [0, 0, 0x80, 0x800, 0x10000][size];
      valid = valid && point >= minimum && point <= 0x10ffff && (point < 0xd800 || point > 0xdfff);
      text += valid ? String.fromCodePoint(point) : "\ufffd";
      offset += valid ? size : 1;
    }
    pending = bytes.slice(offset);
    return text;
  };
}

export function createEventStream(onEvent) {
  const decode = utf8Decoder();
  let buffer = "";

  function emitFrame(frame) {
    let event = "message";
    const lines = [];
    for (const line of frame.split(/\r?\n/)) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      if (line.startsWith("data:")) lines.push(line.slice(5).replace(/^ /, ""));
    }
    if (lines.length) onEvent(event, JSON.parse(lines.join("\n")));
  }

  function pushText(text) {
    buffer += text;
    const frames = buffer.split(/\r?\n\r?\n/);
    buffer = frames.pop();
    frames.forEach(emitFrame);
  }

  return {
    pushText,
    pushBytes: (data) => pushText(decode(data)),
    finish() {
      pushText(decode(null, true));
      if (buffer.trim()) emitFrame(buffer);
      buffer = "";
    },
  };
}
