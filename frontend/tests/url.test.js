import { describe, expect, it } from "vitest";
import { webUrl } from "../src/lib/url.js";

// Solo indirizzi web: il resto (javascript:, data:, file:, vuoti) diventa stringa vuota.
describe("webUrl", () => {
  it("lascia passare http e https", () => {
    expect(webUrl("https://example.org/articolo")).toBe("https://example.org/articolo");
    expect(webUrl(" http://example.org/x?y=1 ")).toBe("http://example.org/x?y=1");
  });
  it("scarta gli schemi pericolosi e quelli sconosciuti", () => {
    expect(webUrl("javascript:alert(document.domain)")).toBe("");
    expect(webUrl("JavaScript:alert(1)")).toBe("");
    expect(webUrl("data:text/html,<script>1</script>")).toBe("");
    expect(webUrl("file:///etc/passwd")).toBe("");
    expect(webUrl("mailto:a@example.org")).toBe("");
  });
  it("scarta vuoti, nulli e testo che non è un indirizzo", () => {
    expect(webUrl("")).toBe("");
    expect(webUrl(null)).toBe("");
    expect(webUrl(undefined)).toBe("");
    expect(webUrl("non un indirizzo")).toBe("");
  });
});
