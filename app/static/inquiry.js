// The form submits customer facts only. Samples never send a label to the server.
const inquiryFields = ['name', 'email', 'phone', 'company', 'location', 'username', 'sender_id', 'message'];

function resetInquiryResult(message) {
  captured = null;
  lastProcessed = null;
  $('replayBtn').disabled = true;
  $('captureResult').innerHTML = '';
  clearWorkflowOutput(message);
}

function inquiryForm() {
  const body = {source: $('source').value};
  for (const field of inquiryFields) body[field] = $(field).value.trim() || null;
  return body;
}

function modeSettings() {
  const mode = $('qualificationMode').value;
  if (mode === 'live' && !$('liveConsent').checked) {
    throw new Error('Confirm the live Gemini request before processing.');
  }
  return {mode, confirm_live: mode === 'live' && $('liveConsent').checked};
}

function showQualificationFailure(failure) {
  let message = failure.http_status === 429
    ? 'Gemini rate limit (HTTP 429). No qualification was produced. Review the error queue and try again only when quota is available.'
    : 'Qualification did not complete. Review the error queue before retrying.';
  if (failure.retry_eligible_at) message += ' Retry eligible at ' + failure.retry_eligible_at + '.';
  return message;
}

async function submitClarification(leadId, message) {
  const settings = modeSettings();
  try {
    const result = await post('/clarify', {lead_id: leadId, message, ...settings});
    if (result.failure) throw new Error(showQualificationFailure(result.failure));
    return result;
  } finally {
    $('liveConsent').checked = false;
  }
}

$('sampleSelect').onchange = () => {
  const sample = examples[$('sampleSelect').value];
  if (!sample) return;
  $('source').value = sample.source;
  for (const field of inquiryFields) $(field).value = sample[field] || '';
  resetInquiryResult('Sample text loaded. Process it to extract and score the inquiry.');
};

for (const field of ['source', ...inquiryFields]) {
  $(field).addEventListener('input', () => resetInquiryResult('Process the current inquiry to view results.'));
}

function updateModeHelp() {
  const live = $('qualificationMode').value === 'live';
  $('liveConsentRow').hidden = !live;
  $('liveConsentRow').style.display = live ? 'block' : 'none';
  $('modeBadge').textContent = live ? 'LIVE AI · SIMULATED ACTIONS' : 'OFFLINE DEMO · SIMULATED ACTIONS';
  $('liveConsent').checked = false;
  $('modeHelp').textContent = live
    ? 'Live mode sends this inquiry to Gemini and reserves one provider attempt. Confirm each request.'
    : 'Offline uses local deterministic extraction. No Gemini requests.';
}
$('qualificationMode').onchange = updateModeHelp;
updateModeHelp();
get('/providers').then(data => {
  const option = $('qualificationMode').querySelector('[value="live"]');
  option.disabled = !data.live.enabled;
  option.textContent = 'Live AI Qualification (Gemini)';
  if (!data.live.enabled) {
    $('modeHelp').textContent = `Offline uses local extraction. Live unavailable: ${data.live.reason || 'unknown reason'}.`;
  }
}).catch(() => {
  $('modeHelp').textContent += ' Provider status could not be refreshed.';
});

$('processBtn').onclick = async () => {
  let settings;
  try {
    settings = modeSettings();
    const inquiry = inquiryForm();
    if (!inquiry.message) throw new Error('Enter an inquiry message first.');
    $('processBtn').disabled = true;
    resetInquiryResult('Capturing and processing the inquiry…');
    captured = await post('/inquiries', inquiry);
    if (!captured.lead_id) throw new Error('Identity conflict requires human review.');
    const result = await post('/qualify', {event_id: captured.event_id, ...settings});
    if (result.failure) throw new Error(showQualificationFailure(result.failure));
    renderProcessed(result);
    $('captureResult').innerHTML = `<div class="notice success">Processed ${esc(result.event_id)} · ${esc(result.provider)} · ${esc(result.qualification_outcome)} · route ${esc(result.route || 'none')}</div>`;
    $('replayBtn').disabled = false;
  } catch (error) {
    $('captureResult').innerHTML = `<div class="notice warning">${esc(error.message)}</div>`;
    $('workflowDetail').innerHTML = empty('Processing did not complete. Review the result or error queue.');
  } finally {
    $('processBtn').disabled = false;
    $('liveConsent').checked = false;
  }
};

$('replayBtn').onclick = async () => {
  if (!captured || !lastProcessed) return;
  try {
    const result = await post(`/leads/${lastProcessed.lead_id}/replay?event_id=${captured.event_id}`, {});
    renderProcessed({...lastProcessed, lead: result.lead});
    $('captureResult').innerHTML = `<div class="notice success">Replay: ${esc(result.qualification_outcome)}</div>`;
  } catch (error) {
    $('captureResult').innerHTML = `<div class="notice warning">${esc(error.message)}</div>`;
  }
};
