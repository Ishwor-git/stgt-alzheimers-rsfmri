import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";

import { createQueryClient } from "@/api";
import { AppRoutes } from "@/pages/AppRoutes";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { ViewportProvider } from "@/theme/ViewportProvider";
import "@/theme/global.css";

const queryClient = createQueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ViewportProvider>
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </ViewportProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
