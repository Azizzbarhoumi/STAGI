/** A centered card for the account pages of the Visiteur (sign in, sign up, email check, password reset). */
import type {ReactNode} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {Center} from '@astryxdesign/core/Center';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';

export function AuthCard({title, subtitle, width = 480, children}: {title: string; subtitle?: string; width?: number; children: ReactNode}) {
  return (
    <Center axis="horizontal" padding={2}>
      <VStack width="100%" maxWidth={width}>
        <Card padding={6} width="100%">
          <VStack gap={4} hAlign="stretch">
            <VStack gap={1}>
              <Heading level={1}>{title}</Heading>
              {subtitle && <Text color="secondary">{subtitle}</Text>}
            </VStack>
            {children}
          </VStack>
        </Card>
      </VStack>
    </Center>
  );
}
