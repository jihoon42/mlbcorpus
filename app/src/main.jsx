import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/nanum-myeongjo/800.css";
import "@fontsource/nanum-gothic/400.css";
import "@fontsource/nanum-gothic/700.css";
import "@fontsource/nanum-gothic/800.css";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/home.css";
import "./styles/read.css";
import "./styles/card.css";
import App from "./App.jsx";

createRoot(document.getElementById("root")).render(<StrictMode><App /></StrictMode>);
