import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {t} from '../lib/i18n';

/** About how many characters fit on one line of a card: past lines × this, the text gets a toggle. */
const CHARS_PER_LINE = 80;

/**
 * A long AI text clamped to a few lines, with "Voir plus" to read all of it. The text is never cut:
 * the clamp is visual only and the whole text stays in the page.
 */
export function ClampedText({
  text,
  lines,
  color,
  charsPerLine = CHARS_PER_LINE,
}: {
  text: string;
  lines: number;
  color?: 'primary' | 'secondary';
  charsPerLine?: number;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const isLong = text.length > lines * charsPerLine;
  return (
    <VStack gap={1} hAlign="start">
      <Text display="block" color={color} maxLines={isLong && !isOpen ? lines : 0} hasTruncateTooltip={false}>
        {text}
      </Text>
      {isLong && (
        <Button
          label={isOpen ? t.common.showLess : t.common.showMore}
          variant="ghost"
          size="sm"
          aria-expanded={isOpen}
          onClick={() => setIsOpen(o => !o)}
        />
      )}
    </VStack>
  );
}
