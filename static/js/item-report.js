// Lock only the current request. A failed request can be retried.
const reportButton = document.getElementById('reportBtn');
if (reportButton) {
  const feedback = document.getElementById('reportFeedback');
  reportButton.addEventListener('click', async () => {
    if (reportButton.disabled) return;
    reportButton.disabled = true;
    reportButton.textContent = 'Sending…';
    feedback.textContent = '';
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(reportButton.dataset.url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'reported from item page' }),
        signal: controller.signal
      });
      if (!response.ok || !(await response.json()).ok) throw new Error();
      reportButton.textContent = 'Reported';
      feedback.textContent = 'Your report was sent for staff review.';
    } catch {
      feedback.textContent = 'We could not confirm your report. Check your connection and try again.';
      reportButton.textContent = 'Retry report';
      reportButton.disabled = false;
    } finally {
      clearTimeout(timer);
    }
  });
}
