interface Invoice {
  invoice_id: number;
  customer_name: string;
  customer_email: string;
  invoice_date: string;
  due_date: string;
  status: string;
  description: string;
  amount: number;
}

type EditableInvoice = Omit<Invoice, "invoice_id">;

const INVOICE_API = "http://127.0.0.1:8001";

const invoiceList = document.querySelector<HTMLDivElement>("#invoice-list");
const pageStatus = document.querySelector<HTMLParagraphElement>("#page-status");
const dialog = document.querySelector<HTMLDialogElement>("#invoice-dialog");
const form = document.querySelector<HTMLFormElement>("#invoice-form");
const dialogTitle = document.querySelector<HTMLHeadingElement>("#dialog-title");
const formStatus = document.querySelector<HTMLParagraphElement>("#form-status");
const closeDialogButton = document.querySelector<HTMLButtonElement>("#close-dialog");
const deleteButton = document.querySelector<HTMLButtonElement>("#delete-invoice");
const saveButton = document.querySelector<HTMLButtonElement>("#save-invoice");
const invoiceIdInput = document.querySelector<HTMLInputElement>("#invoice-id");
const customerNameInput = document.querySelector<HTMLInputElement>("#customer-name");
const customerEmailInput = document.querySelector<HTMLInputElement>("#customer-email");
const invoiceDateInput = document.querySelector<HTMLInputElement>("#invoice-date");
const dueDateInput = document.querySelector<HTMLInputElement>("#due-date");
const statusInput = document.querySelector<HTMLSelectElement>("#invoice-status");
const descriptionInput = document.querySelector<HTMLTextAreaElement>("#description");
const amountInput = document.querySelector<HTMLInputElement>("#amount");

if (
  !invoiceList ||
  !pageStatus ||
  !dialog ||
  !form ||
  !dialogTitle ||
  !formStatus ||
  !closeDialogButton ||
  !deleteButton ||
  !saveButton ||
  !invoiceIdInput ||
  !customerNameInput ||
  !customerEmailInput ||
  !invoiceDateInput ||
  !dueDateInput ||
  !statusInput ||
  !descriptionInput ||
  !amountInput
) {
  throw new Error("The invoice page is missing a required element.");
}

const list = invoiceList;
const statusLine = pageStatus;
const invoiceDialog = dialog;
const invoiceForm = form;
const titleLine = dialogTitle;
const formStatusLine = formStatus;
const closeButton = closeDialogButton;
const removeButton = deleteButton;
const saveChangesButton = saveButton;
const idInput = invoiceIdInput;
const nameInput = customerNameInput;
const emailInput = customerEmailInput;
const dateInput = invoiceDateInput;
const dueInput = dueDateInput;
const stateInput = statusInput;
const notesInput = descriptionInput;
const sumInput = amountInput;

let activeInvoice: Invoice | null = null;
let baselineInvoice: EditableInvoice | null = null;

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-AU", {
    style: "currency",
    currency: "AUD",
  }).format(amount);
}

function statusClass(status: string): string {
  return `status-badge status-${status.toLowerCase()}`;
}

function renderInvoices(invoices: Invoice[]): void {
  list.replaceChildren();

  if (invoices.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No invoices to show.";
    list.append(empty);
    return;
  }

  for (const invoice of invoices) {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "invoice-row";
    row.dataset.invoiceId = String(invoice.invoice_id);
    row.setAttribute("aria-label", `Open invoice ${invoice.invoice_id} for ${invoice.customer_name}`);

    row.innerHTML = `
      <span class="invoice-number">INV-${invoice.invoice_id}</span>
      <span>
        <strong>${escapeHtml(invoice.customer_name)}</strong>
        <small>${escapeHtml(invoice.customer_email)}</small>
      </span>
      <span><span class="${statusClass(invoice.status)}">${escapeHtml(invoice.status)}</span></span>
      <strong class="invoice-amount">${formatCurrency(invoice.amount)}</strong>
    `;
    list.append(row);
  }
}

function escapeHtml(value: string): string {
  const element = document.createElement("span");
  element.textContent = value;
  return element.innerHTML;
}

async function loadInvoices(): Promise<void> {
  statusLine.textContent = "Loading invoices...";
  try {
    const response = await fetch(`${INVOICE_API}/invoices`);
    if (!response.ok) {
      throw new Error(`Could not load invoices (HTTP ${response.status}).`);
    }
    const invoices: Invoice[] = await response.json() as Invoice[];
    renderInvoices(invoices);
    statusLine.textContent = `${invoices.length} invoice${invoices.length === 1 ? "" : "s"}`;
  } catch (error) {
    list.replaceChildren();
    statusLine.textContent = "Invoice server is not reachable.";
  }
}

function editableInvoice(): EditableInvoice {
  return {
    customer_name: nameInput.value.trim(),
    customer_email: emailInput.value.trim(),
    invoice_date: dateInput.value,
    due_date: dueInput.value,
    status: stateInput.value,
    description: notesInput.value.trim(),
    amount: Number(sumInput.value),
  };
}

function hasChanges(): boolean {
  if (!baselineInvoice) {
    return false;
  }
  const current = editableInvoice();
  return (
    current.customer_name !== baselineInvoice.customer_name ||
    current.customer_email !== baselineInvoice.customer_email ||
    current.invoice_date !== baselineInvoice.invoice_date ||
    current.due_date !== baselineInvoice.due_date ||
    current.status !== baselineInvoice.status ||
    current.description !== baselineInvoice.description ||
    current.amount !== baselineInvoice.amount
  );
}

function updateSaveState(): void {
  saveChangesButton.disabled = !hasChanges();
  formStatusLine.textContent = hasChanges() ? "Unsaved changes" : "";
}

async function openInvoice(invoiceId: number): Promise<void> {
  formStatusLine.textContent = "Loading invoice...";
  try {
    const response = await fetch(`${INVOICE_API}/invoices/${invoiceId}`);
    if (!response.ok) {
      throw new Error(`Could not load the invoice (HTTP ${response.status}).`);
    }
    const invoice: Invoice = await response.json() as Invoice;
    activeInvoice = invoice;
    baselineInvoice = {
      customer_name: invoice.customer_name,
      customer_email: invoice.customer_email,
      invoice_date: invoice.invoice_date,
      due_date: invoice.due_date,
      status: invoice.status,
      description: invoice.description,
      amount: invoice.amount,
    };

    titleLine.textContent = `INV-${invoice.invoice_id}`;
    idInput.value = String(invoice.invoice_id);
    nameInput.value = invoice.customer_name;
    emailInput.value = invoice.customer_email;
    dateInput.value = invoice.invoice_date;
    dueInput.value = invoice.due_date;
    stateInput.value = invoice.status;
    notesInput.value = invoice.description;
    sumInput.value = String(invoice.amount);
    formStatusLine.textContent = "";
    saveChangesButton.disabled = true;
    invoiceDialog.showModal();
  } catch (error) {
    statusLine.textContent = `Could not open invoice: ${errorMessage(error)}`;
  }
}

async function saveInvoice(event: SubmitEvent): Promise<void> {
  event.preventDefault();
  if (!activeInvoice || !hasChanges()) {
    formStatusLine.textContent = "No changes to save.";
    return;
  }
  if (!invoiceForm.reportValidity()) {
    return;
  }

  saveChangesButton.disabled = true;
  saveChangesButton.textContent = "Saving...";
  formStatusLine.textContent = "Saving changes...";

  try {
    const response = await fetch(`${INVOICE_API}/invoices/${activeInvoice.invoice_id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(editableInvoice()),
    });
    if (!response.ok) {
      throw new Error(`Save failed (HTTP ${response.status}).`);
    }
    const updated: Invoice = await response.json() as Invoice;
    activeInvoice = updated;
    baselineInvoice = {
      customer_name: updated.customer_name,
      customer_email: updated.customer_email,
      invoice_date: updated.invoice_date,
      due_date: updated.due_date,
      status: updated.status,
      description: updated.description,
      amount: updated.amount,
    };
    formStatusLine.textContent = "Invoice saved.";
    saveChangesButton.disabled = true;
    await loadInvoices();
  } catch (error) {
    formStatusLine.textContent = error instanceof TypeError
      ? "The invoice server is not reachable."
      : `Could not save the invoice: ${errorMessage(error)}`;
    saveChangesButton.disabled = false;
  } finally {
    saveChangesButton.textContent = "Save changes";
  }
}

async function deleteInvoice(): Promise<void> {
  if (!activeInvoice) {
    return;
  }
  if (!window.confirm(`Delete invoice INV-${activeInvoice.invoice_id}? This cannot be undone.`)) {
    return;
  }

  removeButton.disabled = true;
  removeButton.textContent = "Deleting...";
  formStatusLine.textContent = "Deleting invoice...";
  try {
    const response = await fetch(`${INVOICE_API}/invoices/${activeInvoice.invoice_id}`, {
      method: "DELETE",
    });
    if (!response.ok) {
      throw new Error(`Delete failed (HTTP ${response.status}).`);
    }
    invoiceDialog.close();
    activeInvoice = null;
    baselineInvoice = null;
    await loadInvoices();
  } catch (error) {
    formStatusLine.textContent = error instanceof TypeError
      ? "The invoice server is not reachable."
      : `Could not delete the invoice: ${errorMessage(error)}`;
  } finally {
    removeButton.disabled = false;
    removeButton.textContent = "Delete";
  }
}

list.addEventListener("click", (event: MouseEvent) => {
  const target = event.target;
  if (!(target instanceof Element)) {
    return;
  }
  const row = target.closest<HTMLButtonElement>("button[data-invoice-id]");
  if (!row) {
    return;
  }
  void openInvoice(Number(row.dataset.invoiceId));
});

invoiceForm.addEventListener("input", updateSaveState);
invoiceForm.addEventListener("change", updateSaveState);
invoiceForm.addEventListener("submit", (event: SubmitEvent) => void saveInvoice(event));
closeButton.addEventListener("click", () => invoiceDialog.close());
removeButton.addEventListener("click", () => void deleteInvoice());

void loadInvoices();
