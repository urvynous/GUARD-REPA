import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface ExpertReviewItem {
  id: string;
  createdAt: string;
  well: string;
  eventId: string;
  timestamp: string;
  rating: "valid_npt" | "false_positive" | "uncertain";
  reviewer: string;
  notes: string;
}

interface ReviewStore {
  reviews: ExpertReviewItem[];
  validationNote: string;
  addReview: (item: Omit<ExpertReviewItem, "id" | "createdAt">) => void;
  removeReview: (id: string) => void;
  setValidationNote: (note: string) => void;
}

export const useReviewStore = create<ReviewStore>()(
  persist(
    set => ({
      reviews: [],
      validationNote: "",
      addReview: item =>
        set(state => ({
          reviews: [
            {
              ...item,
              id: `REV-${Date.now()}`,
              createdAt: new Date().toISOString(),
            },
            ...state.reviews,
          ],
        })),
      removeReview: id =>
        set(state => ({
          reviews: state.reviews.filter(r => r.id !== id),
        })),
      setValidationNote: validationNote => set({ validationNote }),
    }),
    { name: "guardrepa-expert-reviews-v1" },
  ),
);
