const $ = (selector) => document.querySelector(selector);

async function api(path, method = "GET", body) {
  const res = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) throw new Error(data.error.message);
  return data;
}

function filterQuery() {
  const entries = [...new FormData($("#filters"))].filter(([, value]) => value);
  return new URLSearchParams(entries).toString();
}

async function refresh() {
  const query = filterQuery();
  $("#export").href = `/api/expenses/export.csv?${query}`;
  const [list, summary] = await Promise.all([
    api(`/api/expenses?${query}`),
    api(`/api/reports/summary?${query}`),
  ]);
  $("#total").textContent = `₹${summary.total}`;
  $("#rows").replaceChildren(...list.expenses.map((item) => {
    const row = document.createElement("tr");
    for (const text of [item.spent_on, item.description, item.category, `₹${item.amount}`]) {
      row.insertCell().textContent = text;
    }
    const remove = document.createElement("button");
    remove.textContent = "Delete";
    remove.onclick = () => run(async () => {
      await api(`/api/expenses/${item.id}`, "DELETE");
      await refresh();
    });
    row.insertCell().append(remove);
    return row;
  }));
}

async function run(action) {
  $("#message").textContent = "";
  try {
    await action();
  } catch (err) {
    $("#message").textContent = err.message;
  }
}

$("#login").onsubmit = (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  run(async () => {
    await api(`/api/auth/${event.submitter.value}`, "POST", Object.fromEntries(form));
    $("#login").hidden = true;
    $("#tracker").hidden = false;
    await refresh();
  });
};

$("#add").onsubmit = (event) => {
  event.preventDefault();
  run(async () => {
    await api("/api/expenses", "POST", Object.fromEntries(new FormData(event.target)));
    event.target.reset();
    await refresh();
  });
};

$("#filters").onsubmit = (event) => {
  event.preventDefault();
  run(refresh);
};
