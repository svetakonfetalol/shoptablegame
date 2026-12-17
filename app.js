const form = document.getElementById("orderForm");
const resultBox = document.getElementById("resultBox");
const statusPill = document.getElementById("statusPill");
const prettyReceipt = document.getElementById("prettyReceipt");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusPill.className = "status-pill";
  statusPill.textContent = "Відправляємо...";
  prettyReceipt.textContent = "Обробляємо замовлення на сервері...";

  const formData = new FormData(form);
  const payload = Object.fromEntries(formData.entries());
  payload.customer_age = Number(payload.customer_age);
  payload.quantity = Number(payload.quantity);

  try {
    const response = await fetch("/api/order", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    resultBox.textContent = JSON.stringify(data, null, 2);

    if (data.ok && data.receipt) {
      const r = data.receipt;
      statusPill.className = "status-pill ok";
      statusPill.textContent = "Успішно";

      prettyReceipt.innerHTML = `
        <div class="receipt-row"><span>Гра</span><strong>${r.game} ×${r.quantity}</strong></div>
        <div class="receipt-row"><span>Покупець</span><strong>${r.customer}</strong></div>
        <div class="receipt-row"><span>Статус</span><strong>${r.status}</strong></div>
        <div class="receipt-row"><span>Промокод</span><strong>${r.promo ?? "—"}</strong></div>
        <div class="receipt-row"><span>Залишок на складі</span><strong>${r.remaining_stock} шт.</strong></div>
        <div class="receipt-row"><span>До сплати</span><span class="price-total">${r.final_price_uah} грн</span></div>
        ${data.warning ? `<div class="warning-box">⚠️ ${data.warning}</div>` : ""}
      `;
    } else {
      statusPill.className = "status-pill err";
      statusPill.textContent = "Відхилено";
      prettyReceipt.innerHTML = `<div class="warning-box">⛔ ${data.message ?? "Помилка замовлення"}</div>`;
    }
  } catch (err) {
    statusPill.className = "status-pill err";
    statusPill.textContent = "Помилка мережі";
    prettyReceipt.textContent = "Не вдалося з'єднатися з сервером.";
    resultBox.textContent = "Помилка запиту: " + err.message;
  }
});
