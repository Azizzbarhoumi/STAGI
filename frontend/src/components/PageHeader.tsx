import type {ReactNode} from 'react';
import {HStack} from '@astryxdesign/core/HStack';
import {VStack} from '@astryxdesign/core/VStack';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';

/** Page title, one line of context and the page's actions (they wrap under the title on a phone). */
export function PageHeader({title, description, actions}: {title: string; description?: ReactNode; actions?: ReactNode}) {
  return (
    <HStack gap={4} justify="between" vAlign="start" wrap="wrap">
      <VStack gap={1}>
        <Heading level={1}>{title}</Heading>
        {description && <Text color="secondary">{description}</Text>}
      </VStack>
      {actions && (
        <HStack gap={2} vAlign="center" wrap="wrap">
          {actions}
        </HStack>
      )}
    </HStack>
  );
}
