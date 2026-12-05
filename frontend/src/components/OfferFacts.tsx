/** The facts of an offer (organisme, city, duration, pay, deadline, skills), on the public and student detail. */
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import type {Schemas} from '../api/client';
import {formatDate} from '../lib/dates';
import {t} from '../lib/i18n';
import {SkillChip} from './SkillChip';

export function OfferFacts({offre, organismeHref}: {offre: Schemas['OffreOut']; organismeHref?: string}) {
  const o = offre;
  return (
    <Card>
      <VStack gap={4}>
        <Heading level={2}>{t.offers.description}</Heading>
        <Text display="block">{o.description}</Text>
        <MetadataList label={{width: 150}}>
          <MetadataListItem label={t.offers.organisme}>
            {organismeHref ? <Link href={organismeHref}>{o.organisme.raison_sociale}</Link> : <Text>{o.organisme.raison_sociale}</Text>}
          </MetadataListItem>
          {o.ville && (
            <MetadataListItem label={t.offers.city}>
              <Text>{o.ville}</Text>
            </MetadataListItem>
          )}
          {o.domaine && (
            <MetadataListItem label={t.offers.domain}>
              <Text>{o.domaine}</Text>
            </MetadataListItem>
          )}
          {o.duree != null && (
            <MetadataListItem label={t.offers.duration}>
              <Text>{t.common.months(o.duree)}</Text>
            </MetadataListItem>
          )}
          <MetadataListItem label={t.offers.pay}>
            <Text>{o.remuneration ? t.common.perMonth(o.remuneration) : t.offers.unpaid}</Text>
          </MetadataListItem>
          {o.date_limite && (
            <MetadataListItem label={t.offers.deadline}>
              <Text>{formatDate(o.date_limite)}</Text>
            </MetadataListItem>
          )}
          {o.date_publication && (
            <MetadataListItem label={t.offers.published}>
              <Text>{formatDate(o.date_publication)}</Text>
            </MetadataListItem>
          )}
        </MetadataList>
        <VStack gap={2}>
          <Text type="label" color="secondary">
            {t.offers.requiredSkills}
          </Text>
          <HStack gap={2} wrap="wrap">
            {o.competences.map(s => (
              <SkillChip key={s} label={s} />
            ))}
          </HStack>
        </VStack>
      </VStack>
    </Card>
  );
}
