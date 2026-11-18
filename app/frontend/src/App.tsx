import { text } from "@/config/text";
import { ThemeProvider } from "@/theme/ThemeProvider";
import "@/theme/global.css";

// Layout and pages arrive in rounds F3-F5.
export function App() {
  return (
    <ThemeProvider>
      <h1>{text.appName}</h1>
    </ThemeProvider>
  );
}
