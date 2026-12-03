# 08 · Personal data breach response

A breach is any security incident causing accidental or unlawful destruction, loss, alteration, unauthorised
disclosure of, or access to personal data. Examples: a message sent to the wrong person, a leaked key, a compromised
staff account, a misconfigured permission.

## Timeline
| When | Who | Action |
|---|---|---|
| Immediately | Whoever spots it | Tell the Ascend privacy lead `[name, mobile]`. Don't delete evidence. |
| Within 1 hour | Ascend | **Contain:** rotate the affected keys (bus key, inbox token, sync secret, agent key, connections), disable affected accounts or scenarios, pause the AI if relevant. Start an incident log (time, facts, actions). |
| Within 24 hours | Ascend | **Notify each affected clinic** (controller), per DPA clause 6: what happened, data and people affected (approx.), likely consequences, what's been done. Update as facts emerge. |
| Within 72 hours of the clinic becoming aware | Clinic (with Ascend's help) | **Notify the ICO** unless the breach is unlikely to result in a risk to people. Health data usually means it is reportable. ico.org.uk/report-a-breach, 0303 123 1113. |
| Without undue delay | Clinic | **Tell affected patients** if high risk (likely for health data exposure): plain-language what happened, what to do, contact. |
| Within 2 weeks | Ascend | Root cause, fix, lessons learned; update the DPIA and security measures. |

## Key rotation cheat-sheet
| Secret | Where it lives | How to rotate |
|---|---|---|
| Event bus key | `make/.secrets/bus_key` + 7 Make scenarios | Replace the file, regenerate and redeploy callers, then Scenario 1 |
| Inbox API token | Lovable secret `INBOX_API_TOKEN` + Make Scenario 3 | New value in both; republish inbox |
| Make sync secret | Lovable `MAKE_SYNC_SECRET` + Make API-key connection | New value in both; republish |
| Agent data key | Lovable `ASCEND_DATA_KEY` + Anthropic vault | New value in both; republish |
| Google lead keys | Make Settings data store + Google Ads form | Change both |
| Connections (Gmail, Google, Twilio, Claude) | Make connections | Reauthorise / regenerate keys |

Every breach goes in the breach log (date, facts, effects, actions, ICO notified Y/N and why), even ones not reported.
