import { create } from "zustand";

interface TopupState {
  isOpen: boolean;
  open: () => void;
  close: () => void;
}

export const useTopupStore = create<TopupState>((set) => ({
  isOpen: false,
  open: () => set({ isOpen: true }),
  close: () => set({ isOpen: false }),
}));
