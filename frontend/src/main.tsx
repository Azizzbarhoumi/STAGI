import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@astryxdesign/core/reset.css";
import "@astryxdesign/core/astryx.css";
import "@astryxdesign/theme-neutral/fonts.css";
import { Theme } from "@astryxdesign/core/theme";
import { LanguageProvider } from "./components/LanguageProvider";
import { themes, defaultThemeSlug } from "./astryx-themes";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* French by default, English on request: our strings and the components' own ("facultatif", "Fermer"...) */}
    <LanguageProvider>
      {/* always light, like the mockups and the demo screenshots, whatever the OS setting */}
      <Theme theme={themes[defaultThemeSlug]} mode="light">
        <App />
      </Theme>
    </LanguageProvider>
  </StrictMode>,
);
