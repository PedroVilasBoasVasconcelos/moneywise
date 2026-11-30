function setTransactionType(type) {
  document.getElementById("transaction_type").value = type;
  updateCategoryOptions(type);
}

function updateCategoryOptions(type) {
  const categorySelect = document.getElementById("category");
  if (!categorySelect) return;

  Array.from(categorySelect.options).forEach((option) => {
    if (!option.dataset.categoryType) return;
    option.hidden = Boolean(type && option.dataset.categoryType !== type);
    option.disabled = option.hidden;
  });

  const selectedOption = categorySelect.selectedOptions[0];
  if (selectedOption?.dataset.categoryType && selectedOption.hidden) {
    categorySelect.value = "";
  }
}

function changeButtonColor(button) {
  document
    .querySelectorAll(".transaction-type-buttons button")
    .forEach((btn) => {
      btn.classList.remove("active");
      btn.style.backgroundColor = "";
      btn.style.color = btn.classList.contains("income-btn")
        ? "#53D6A0"
        : "#FF7B88";
    });

  if (button) {
    button.classList.add("active");
    button.style.backgroundColor = button.classList.contains("income-btn")
      ? "#1A3C35"
      : "#3A2535";
    button.style.color = button.classList.contains("income-btn")
      ? "#53D6A0"
      : "#FF7B88";
  }
}

function toggleNumberOfPayments() {
  const checkbox = document.getElementById("checkbox");
  const container = document.getElementById("number-of-payments-container");
  const input = document.getElementById("number_of_payments");
  const automaticRepeat = document.getElementById("repeat_automatically");

  if (!checkbox || !container || !input) {
    return;
  }

  if (checkbox.checked && automaticRepeat) {
    automaticRepeat.checked = false;
    toggleAutomaticRepeat();
  }

  if (automaticRepeat) {
    automaticRepeat.disabled = checkbox.checked;
  }

  if (checkbox.checked) {
    container.style.display = "block";
    input.setAttribute("required", "required");
  } else {
    container.style.display = "none";
    input.removeAttribute("required");
  }
}

function toggleAutomaticRepeat() {
  const checkbox = document.getElementById("repeat_automatically");
  const options = document.getElementById("auto-repeat-options");
  const frequency = document.getElementById("repeat_frequency");
  const installmentCheckbox = document.getElementById("checkbox");
  const installmentContainer = document.getElementById(
    "number-of-payments-container"
  );
  const installmentCount = document.getElementById("number_of_payments");

  if (!checkbox || !options || !frequency) {
    return;
  }

  if (checkbox.checked && installmentCheckbox) {
    installmentCheckbox.checked = false;
    installmentCheckbox.disabled = true;
    if (installmentContainer) {
      installmentContainer.style.display = "none";
    }
    if (installmentCount) {
      installmentCount.removeAttribute("required");
    }
  } else if (installmentCheckbox) {
    installmentCheckbox.disabled = false;
  }

  options.style.display = checkbox.checked ? "grid" : "none";
  frequency.required = checkbox.checked;
}

function setupNumberStepper(input) {
  if (!input || input.closest(".number-stepper")) {
    return;
  }

  const wrapper = document.createElement("div");
  wrapper.className = "number-stepper";

  const controls = document.createElement("div");
  controls.className = "number-stepper-controls";

  const incrementButton = document.createElement("button");
  incrementButton.type = "button";
  incrementButton.setAttribute("aria-label", "Aumentar número de parcelas");
  incrementButton.innerHTML =
    '<i class="bi bi-chevron-up" aria-hidden="true"></i>';

  const decrementButton = document.createElement("button");
  decrementButton.type = "button";
  decrementButton.setAttribute("aria-label", "Diminuir número de parcelas");
  decrementButton.innerHTML =
    '<i class="bi bi-chevron-down" aria-hidden="true"></i>';

  input.parentNode.insertBefore(wrapper, input);
  wrapper.appendChild(input);
  controls.appendChild(incrementButton);
  controls.appendChild(decrementButton);
  wrapper.appendChild(controls);

  const updateValue = (direction) => {
    if (!input.value) {
      input.value = input.min || "1";
    }

    if (direction === "up") {
      input.stepUp();
    } else {
      input.stepDown();
    }

    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
  };

  incrementButton.addEventListener("click", () => updateValue("up"));
  decrementButton.addEventListener("click", () => updateValue("down"));
}

document.addEventListener("DOMContentLoaded", () => {
  const transactionType = document
    .getElementById("transaction_type")
    .value.trim();
  updateCategoryOptions(transactionType);

  if (transactionType === "income") {
    changeButtonColor(document.getElementById("income-btn"));
  } else if (transactionType === "expense") {
    changeButtonColor(document.getElementById("expense-btn"));
  }

  toggleNumberOfPayments();

  const recurringCheckbox = document.getElementById("checkbox");
  if (recurringCheckbox) {
    recurringCheckbox.addEventListener("change", toggleNumberOfPayments);
  }

  const automaticRepeatCheckbox = document.getElementById(
    "repeat_automatically"
  );
  if (automaticRepeatCheckbox) {
    automaticRepeatCheckbox.addEventListener("change", toggleAutomaticRepeat);
    toggleAutomaticRepeat();
  }

  setupNumberStepper(document.getElementById("number_of_payments"));

  const transactionDateInput = document.getElementById("transaction_date");
  if (
    transactionDateInput &&
    typeof transactionDateInput.showPicker === "function"
  ) {
    const openTransactionDatePicker = () => {
      try {
        transactionDateInput.showPicker();
      } catch (error) {
        transactionDateInput.focus();
      }
    };

    transactionDateInput.addEventListener("click", () => {
      openTransactionDatePicker();
    });

    transactionDateInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openTransactionDatePicker();
      }
    });
  }

  document.querySelectorAll("select option").forEach((option) => {
    option.style.color = option.disabled ? "gray" : "white";
  });
});
