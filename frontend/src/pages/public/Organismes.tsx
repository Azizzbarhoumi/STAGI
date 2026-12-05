/** CU05: the verified organismes and their published offers. */
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {HStack} from '@astryxdesign/core/HStack';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Loaded} from '../../components/States';

export default function OrganismesPage() {
  const orgs = useApi(() => call(api.GET('/organismes')));
  return (
    <VStack gap={5}>
      <PageHeader title={t.offers.orgsTitle} description={t.offers.orgsText} />
      <Loaded state={orgs} empty={{when: d => !d.length, title: t.offers.noOrgsTitle}}>
        {list => (
          <Grid columns={{minWidth: 300, max: 3}} gap={4} align="stretch">
            {list.map(o => (
              <Card key={o.id}>
                <VStack gap={2}>
                  <Heading level={2}>{o.raison_sociale}</Heading>
                  <Text color="secondary">{[o.secteur, o.adresse].filter(Boolean).join(' · ')}</Text>
                  {o.description && <Text maxLines={3}>{o.description}</Text>}
                  <HStack justify="between" vAlign="center" wrap="wrap" gap={2}>
                    <Text weight="semibold">{t.offers.orgOffers(o.nb_offres)}</Text>
                    <Button label={t.common.open} href={`/organismes/${o.id}`} />
                  </HStack>
                </VStack>
              </Card>
            ))}
          </Grid>
        )}
      </Loaded>
    </VStack>
  );
}
