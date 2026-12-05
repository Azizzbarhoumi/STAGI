import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@astryxdesign/core/reset.css";
import "@astryxdesign/core/astryx.css";
import "@astryxdesign/theme-neutral/fonts.css";
import { Theme } from "@astryxdesign/core/theme";
import { InternationalizationProvider } from "@astryxdesign/core/i18n";
import frFR from "@astryxdesign/core/locales/fr-FR.generated.js";
import { themes, defaultThemeSlug } from "./astryx-themes";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* French for the strings of the components too ("facultatif", "Fermer"...) */}
    <InternationalizationProvider locale="fr-FR" messages={{ "fr-FR": frFR }}>
      {/* always light, like the mockups and the demo screenshots, whatever the OS setting */}
      <Theme theme={themes[defaultThemeSlug]} mode="light">
        <App />
      </Theme>
    </InternationalizationProvider>
  </StrictMode>,
);
