// The credits and the one invitation to get in touch (SPEC section 10), shown in the help panel and at the bottom of
// the Almanac only. This block follows the Virtualux brand guidelines (dark green, neon-green logo and button); the
// rest of the interface keeps usaciv's look. While visit statistics are switched on (app/analytics.js has a project
// key), a last line says how visits are counted, with the privacy policy.
import { esc } from "../format.js";
import { t } from "../strings.js";
import { analyticsConfigured } from "../app/analytics.js";

export function creditsHtml() {
  return `<aside class="vx-credits" aria-label="${esc(t("almanac.madeBy"))}">
    <a class="vx-logo" href="${esc(t("site.virtualuxUrl"))}" target="_blank" rel="noopener"><img src="img/virtualux-logo.png"
      alt="${esc(t("site.logoAlt"))}" width="2481" height="1754" loading="lazy" decoding="async"></a>
    <p class="vx-credit">${t("site.creditHtml", { virtualux: t("site.virtualuxUrl"), usaciv: t("site.usacivUrl") })}</p>
    <p class="vx-cta">${esc(t("site.contactText"))}</p>
    <a class="vx-btn" href="${esc(t("site.contactUrl"))}" target="_blank" rel="noopener" data-track="contact">${esc(t("site.contactButton"))}</a>
    ${analyticsConfigured() ? `<p class="vx-privacy">${t("site.analyticsNoteHtml", { privacy: t("site.privacyUrl") })}</p>` : ""}
  </aside>`;
}
