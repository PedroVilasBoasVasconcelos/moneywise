function closeFilterModal(event) {
  if (event.target === document.getElementById("filterModal") || event.target === document.getElementById("closeModal")) {
      document.getElementById("filterModal").style.display = "none";
  }
}

document.addEventListener('DOMContentLoaded', function() {
    const filterType = document.getElementById("filter-type");
    const filterCategory = document.getElementById("filter-category");

    function updateFilterCategories() {
      const selectedType = filterType.value;
      Array.from(filterCategory.options).forEach((option) => {
        if (!option.dataset.categoryType) return;
        option.hidden = Boolean(
          selectedType && option.dataset.categoryType !== selectedType,
        );
        option.disabled = option.hidden;
      });

      const selectedOption = filterCategory.selectedOptions[0];
      if (selectedOption?.dataset.categoryType && selectedOption.hidden) {
        filterCategory.value = "";
      }
    }

    filterType.addEventListener("change", updateFilterCategories);
    updateFilterCategories();

    document.getElementById("filter-button").addEventListener("click", function () {
      document.getElementById("filterModal").style.display = "block";
    });

    document.getElementById('clearFilters').addEventListener('click', function () {
      document.getElementById('filter-type').value = '';
      document.getElementById('filter-category').value = '';
      updateFilterCategories();
      document.getElementById('filter-start-date').value = '';
      document.getElementById('filter-end-date').value = '';
      document.getElementById('filter-min-amount').value = '';
      document.getElementById('filter-max-amount').value = '';
      document.getElementById('filter-payment-method').value = '';
    });
});