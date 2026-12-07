import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import { Glass, Button } from "glisse";

function FeedCopy({ field }) {
  const [message, setMessage] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(field.value);
      setMessage("Ссылка скопирована");
    } catch {
      field.focus();
      field.select();
      setMessage("Скопируйте выделенную ссылку");
    }
  }
  return <><Button type="button" onClick={copy}>Скопировать адрес</Button>
    <span role="status">{message}</span></>;
}

// Static links and article text stay in the document even when the renderer is unavailable.
for (const slot of document.querySelectorAll("[data-glass-material]")) {
  const variant = slot.dataset.glassMaterial;
  createRoot(slot).render(<Glass variant={variant}
    style={{width: "100%", height: "100%", borderRadius: "inherit"}} />);
}
const copySlot = document.querySelector("[data-feed-copy]");
if (copySlot) {
  const field = document.getElementById("rss-address");
  if (field) createRoot(copySlot).render(<FeedCopy field={field} />);
}
