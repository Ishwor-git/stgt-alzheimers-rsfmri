import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";

import { createQueryClient } from "@/api";
import { AppLayout } from "@/components";
import { text } from "@/config/text";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { ViewportProvider } from "@/theme/ViewportProvider";
import "@/theme/global.css";

const queryClient = createQueryClient();

// Routes and pages arrive in F5.
export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ViewportProvider>
          <BrowserRouter>
            <AppLayout>
              <h1>{text.nav.overview}</h1>
            </AppLayout>
          </BrowserRouter>
        </ViewportProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
