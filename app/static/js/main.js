// VendorBridge ERP - Main JS File

document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss alert notifications after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bootstrapAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bootstrapAlert) {
                bootstrapAlert.close();
            }
        }, 5000);
    });

    // Client-side table search/filter
    const searchInputs = document.querySelectorAll('[data-search-table]');
    searchInputs.forEach(input => {
        input.addEventListener('keyup', function() {
            const tableId = this.getAttribute('data-search-table');
            const table = document.getElementById(tableId);
            const query = this.value.toLowerCase();
            const rows = table.querySelectorAll('tbody tr');

            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                if (text.includes(query)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    });

    // Client-side GST and Total Calculator for Invoice form
    const poSelect = document.getElementById('purchase_order_id');
    if (poSelect) {
        poSelect.addEventListener('change', function() {
            const selectedOption = this.options[this.selectedIndex];
            const amount = selectedOption.getAttribute('data-amount');
            
            const subtotalInput = document.getElementById('subtotal');
            const gstInput = document.getElementById('gst');
            const totalInput = document.getElementById('total');

            if (subtotalInput && amount) {
                const subtotal = parseFloat(amount);
                const gst = Math.round(subtotal * 0.18 * 100) / 100;
                const total = Math.round((subtotal + gst) * 100) / 100;

                subtotalInput.value = subtotal.toFixed(2);
                gstInput.value = gst.toFixed(2);
                totalInput.value = total.toFixed(2);
            }
        });
    }

    // Toggle Vendor registration inputs in signup screen
    const roleSelect = document.getElementById('role');
    if (roleSelect) {
        roleSelect.addEventListener('change', function() {
            const vendorFields = document.getElementById('vendor-specific-fields');
            if (vendorFields) {
                if (this.value === 'Vendor') {
                    vendorFields.style.display = 'block';
                } else {
                    vendorFields.style.display = 'none';
                }
            }
        });
        // Run once on load to initialize
        roleSelect.dispatchEvent(new Event('change'));
    }

    const vendorModeRadios = document.querySelectorAll('input[name="vendor_mode"]');
    vendorModeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            const existingDiv = document.getElementById('existing-vendor-section');
            const newDiv = document.getElementById('new-vendor-section');
            if (this.value === 'existing') {
                if (existingDiv) existingDiv.style.display = 'block';
                if (newDiv) newDiv.style.display = 'none';
            } else {
                if (existingDiv) existingDiv.style.display = 'none';
                if (newDiv) newDiv.style.display = 'block';
            }
        });
    });
});

// Utility: Confirm Delete action
function confirmDelete(message) {
    return confirm(message || "Are you sure you want to delete this item? This action cannot be undone.");
}

// Utility: Print Invoice/Document
function printDocument() {
    window.print();
}
