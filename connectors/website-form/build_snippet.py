"""Builds the copy-paste snippet a clinic adds to its website (one block, no hosting needed).
Usage: python3 build_snippet.py <clinic_id> [privacy_url] > snippet.html
"""
import sys, pathlib, html

clinic = sys.argv[1] if len(sys.argv) > 1 else "YOUR-CLINIC-ID"
privacy = sys.argv[2] if len(sys.argv) > 2 else "/privacy"
js = pathlib.Path(__file__).with_name("dental-hub-form.js").read_text()
print(f'''<!-- Dental Hub enquiry form: paste into a "Custom HTML" / "Embed code" block -->
<div class="dh-enquiry" data-clinic="{html.escape(clinic)}" data-privacy-url="{html.escape(privacy)}"></div>
<script>
{js}</script>''')
