import React from 'react';
import { Bookmark, BookmarkCheck } from 'lucide-react';
import { useSaved, SavedItem } from '../../context/SavedContext';

/** Save / unsave an item to My Space. */
export const SaveButton: React.FC<{ item: Omit<SavedItem, 'savedAt'> }> = ({ item }) => {
  const { isSaved, toggleSave } = useSaved();
  const saved = isSaved(item.id);
  return (
    <button onClick={() => toggleSave(item)} className="btn-secondary" aria-pressed={saved}>
      {saved ? <BookmarkCheck className="w-4 h-4 text-accent-700" /> : <Bookmark className="w-4 h-4" />}
      {saved ? 'Saved' : 'Save'}
    </button>
  );
};

export default SaveButton;
