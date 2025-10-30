(function() {
	'use strict';

	// Bootstrap client-side validation styling
	const forms = document.querySelectorAll('.needs-validation');
	Array.prototype.slice.call(forms).forEach(function(form) {
		form.addEventListener('submit', function(event) {
			if (!form.checkValidity()) {
				event.preventDefault();
				event.stopPropagation();
			}
			form.classList.add('was-validated');
		}, false);
	});

	// Queue poller for display page
	const queueNumberEl = document.getElementById('queue-number');
	if (queueNumberEl) {
		setInterval(async () => {
			try {
				const res = await fetch('/api/queue/current');
				if (!res.ok) return;
				const data = await res.json();
				queueNumberEl.textContent = data.current_queue_number ?? '-';
			} catch (e) {
				// ignore network errors
			}
		}, 3000);
	}
})();
