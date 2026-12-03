/* Dental Hub enquiry form - drop-in widget.
 * Renders into every <div class="dh-enquiry" data-clinic="CLINIC_ID"></div> on the page.
 * Optional attributes: data-privacy-url, data-heading, data-button.
 * Captures gclid / fbclid / utm_* from the landing URL and keeps them for 90 days so attribution
 * survives page-to-page browsing. Posts form-encoded (no CORS preflight) to the Dental Hub intake.
 */
(function () {
  var ENDPOINT = "https://hook.eu2.make.com/c79j577b2vrpaiwnr87g5s64vtqnbnk8";
  var TRACK = ["gclid", "fbclid", "utm_source", "utm_medium", "utm_campaign"];
  var STORE = "dh_attribution";
  var TTL = 90 * 24 * 3600 * 1000;

  function attribution() {
    var saved = {};
    try { saved = JSON.parse(localStorage.getItem(STORE) || "{}"); } catch (e) {}
    if (saved.t && Date.now() - saved.t > TTL) saved = {};
    var q = new URLSearchParams(location.search), fresh = false;
    TRACK.forEach(function (k) { if (q.get(k)) { saved[k] = q.get(k); fresh = true; } });
    if (fresh) {
      if (q.get("gclid")) delete saved.fbclid;   // latest ad click wins
      if (q.get("fbclid")) delete saved.gclid;
      saved.t = Date.now();
      try { localStorage.setItem(STORE, JSON.stringify(saved)); } catch (e) {}
    }
    return saved;
  }

  var CSS = ".dh-f{font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1e293b;max-width:520px;box-sizing:border-box}" +
    ".dh-f *{box-sizing:border-box}.dh-f h3{font-size:1.35em;margin:0 0 .25em}.dh-f p.dh-sub{margin:0 0 1em;color:#475569}" +
    ".dh-f label{display:block;font-weight:600;font-size:.9em;margin:.8em 0 .3em}" +
    ".dh-f input[type=text],.dh-f input[type=tel],.dh-f input[type=email],.dh-f select,.dh-f textarea{width:100%;padding:.7em .8em;border:1px solid #cbd5e1;border-radius:8px;font:inherit;background:#fff;color:inherit}" +
    ".dh-f textarea{min-height:90px;resize:vertical}.dh-f input:focus,.dh-f select:focus,.dh-f textarea:focus{outline:2px solid #0d9488;outline-offset:1px;border-color:#0d9488}" +
    ".dh-f .dh-chk{display:flex;gap:.6em;align-items:flex-start;font-weight:400;font-size:.88em;color:#334155;margin-top:.9em}.dh-f .dh-chk input{margin-top:.25em;flex:none;width:18px;height:18px}" +
    ".dh-f button{margin-top:1.1em;width:100%;padding:.85em;border:0;border-radius:8px;background:#0d9488;color:#fff;font:600 1em system-ui,sans-serif;cursor:pointer}" +
    ".dh-f button:disabled{opacity:.6;cursor:wait}.dh-f .dh-err{color:#b91c1c;font-size:.88em;margin-top:.6em}" +
    ".dh-f .dh-hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}" +
    ".dh-f .dh-ok{padding:1.2em;border:1px solid #99f6e4;background:#f0fdfa;border-radius:10px}.dh-f small{color:#64748b}";

  function el(html) { var d = document.createElement("div"); d.innerHTML = html; return d.firstElementChild; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function ukPhone(v) { var d = v.replace(/[^0-9]/g, ""); return /^(0|44)[1-9][0-9]{8,9}$/.test(d); }

  function render(box) {
    var clinic = box.getAttribute("data-clinic");
    if (!clinic) { box.textContent = "Dental Hub form: missing data-clinic"; return; }
    var privacy = box.getAttribute("data-privacy-url") || "#";
    var heading = box.getAttribute("data-heading") || "Book your implant consultation";
    var button = box.getAttribute("data-button") || "Send my enquiry";
    var uid = "dh" + Math.random().toString(36).slice(2, 8);
    var form = el(
      '<form class="dh-f" novalidate>' +
      "<h3>" + esc(heading) + "</h3>" +
      '<p class="dh-sub">Tell us a little about what you\'re looking for and we\'ll text you back within a minute.</p>' +
      '<label for="' + uid + 'n">Your name</label><input id="' + uid + 'n" type="text" name="name" autocomplete="name" required>' +
      '<label for="' + uid + 'p">Mobile number</label><input id="' + uid + 'p" type="tel" name="phone" autocomplete="tel" inputmode="tel" placeholder="07..." required>' +
      '<label for="' + uid + 'e">Email <small>(optional)</small></label><input id="' + uid + 'e" type="email" name="email" autocomplete="email">' +
      '<label for="' + uid + 't">What are you interested in?</label><select id="' + uid + 't" name="treatment">' +
      "<option>Not sure yet</option><option>Single dental implant</option><option>Multiple implants</option>" +
      "<option>Full arch / All-on-4 (whole upper or lower teeth)</option><option>Implant-retained dentures</option></select>" +
      '<label for="' + uid + 'm">Anything you\'d like us to know? <small>(optional)</small></label><textarea id="' + uid + 'm" name="message"></textarea>' +
      '<div class="dh-hp" aria-hidden="true"><label>Company website<input type="text" name="company_website" tabindex="-1" autocomplete="off"></label></div>' +
      '<label class="dh-chk"><input type="checkbox" name="consent_contact" value="yes" required><span>I agree to be contacted by text, phone or email about my enquiry. Messages may be sent by an automated assistant; a member of our team is always available. See our <a href="' + esc(privacy) + '" target="_blank" rel="noopener">privacy notice</a>.</span></label>' +
      '<label class="dh-chk"><input type="checkbox" name="consent_marketing" value="true"><span>Also send me occasional updates and offers (optional, unsubscribe any time).</span></label>' +
      '<button type="submit">' + esc(button) + "</button>" +
      '<div class="dh-err" role="alert" hidden></div>' +
      "</form>");
    box.innerHTML = "";
    box.appendChild(form);
    var started = Date.now();
    var err = form.querySelector(".dh-err");
    function fail(msg) { err.textContent = msg; err.hidden = false; }
    form.addEventListener("input", function () { err.hidden = true; });

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      err.hidden = true;
      var f = form.elements;
      if (!f.name.value.trim()) return fail("Please tell us your name.");
      if (!ukPhone(f.phone.value)) return fail("Please enter a valid UK mobile number so we can text you back.");
      if (!f.consent_contact.checked) return fail("Please tick the box so we can contact you about your enquiry.");
      var body = new URLSearchParams({
        clinic_id: clinic,
        name: f.name.value.trim(), phone: f.phone.value.trim(), email: f.email.value.trim(),
        treatment: f.treatment.value, message: f.message.value.trim(),
        consent_contact: "yes", consent_marketing: f.consent_marketing.checked ? "true" : "",
        company_website: f.company_website.value,
        elapsed_ms: String(Date.now() - started),
        page_url: location.href.split("?")[0]
      });
      var a = attribution();
      TRACK.forEach(function (k) { if (a[k]) body.append(k, a[k]); });
      var btn = form.querySelector("button");
      btn.disabled = true; btn.textContent = "Sending...";
      fetch(ENDPOINT, { method: "POST", body: body })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok && j.ok !== false, j: j }; }); })
        .then(function (res) {
          if (!res.ok) throw new Error((res.j && res.j.error) || "failed");
          var first = esc(f.name.value.trim().split(" ")[0]);
          form.innerHTML = '<div class="dh-ok"><h3>Thanks ' + first + "!</h3><p>We've got your enquiry. You'll get a text from us in the next minute or two. If you'd rather talk, just reply to it and we'll call you.</p></div>";
          try { window.dataLayer && window.dataLayer.push({ event: "dental_hub_enquiry", treatment: f.treatment.value }); } catch (e) {}
          try { window.fbq && window.fbq("track", "Lead"); } catch (e) {}
        })
        .catch(function (e) {
          btn.disabled = false; btn.textContent = button;
          fail(e && e.message && e.message !== "failed" && e.message !== "Failed to fetch" ? e.message : "Sorry, something went wrong. Please try again or give us a call.");
        });
    });
  }

  function init() {
    var boxes = document.querySelectorAll(".dh-enquiry:not([data-dh-ready])");
    if (!boxes.length) return;
    attribution();
    if (!document.getElementById("dh-form-css")) {
      var s = document.createElement("style"); s.id = "dh-form-css"; s.textContent = CSS; document.head.appendChild(s);
    }
    for (var i = 0; i < boxes.length; i++) { boxes[i].setAttribute("data-dh-ready", "1"); render(boxes[i]); }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
