import { BrowserRouter } from "react-router-dom";

import { AppLayout } from "@/components";
import { text } from "@/config/text";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { ViewportProvider } from "@/theme/ViewportProvider";
import "@/theme/global.css";

// Routes and pages arrive in F5.
export function App() {
  return (
    <ThemeProvider>
      <ViewportProvider>
        <BrowserRouter>
          <AppLayout>
            <h1>{text.nav.overview}</h1>
          </AppLayout>
        </BrowserRouter>
      </ViewportProvider>
    </ThemeProvider>
  );
}
