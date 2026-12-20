import { createContext, useContext } from "react";
import type { PublicConfig } from "./api";

export const ConfigContext = createContext<PublicConfig | null>(null);
export const useConfig = () => useContext(ConfigContext);
