/** CU10 Consulter ses offres favorites. */
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Button} from '@astryxdesign/core/Button';
import {Text} from '@astryxdesign/core/Text';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {OfferCard} from '../../components/OfferList';
import {Loaded} from '../../components/States';

export default function FavorisPage() {
  const favs = useApi(() => call(api.GET('/etudiant/favoris')));
  return (
    <VStack gap={5}>
      <PageHeader title={t.favorites.title} description={t.favorites.text} />
      <Loaded
        state={favs}
        empty={{when: d => !d.length, title: t.favorites.noneTitle, description: t.favorites.noneText, actions: <Button label={t.nav.searchOffers} href="/etudiant/offres" />}}>
        {list => (
          <Grid columns={{minWidth: 340, max: 2}} gap={4} align="stretch">
            {list.map(f => (
              <VStack key={f.offre.id} gap={1}>
                <OfferCard offre={{...f.offre, est_favori: true}} href={`/etudiant/offres/${f.offre.id}`} canFavorite onChanged={() => void favs.reload()} />
                <Text type="supporting" color="secondary">
                  {t.favorites.added(formatDate(f.date_ajout))}
                </Text>
              </VStack>
            ))}
          </Grid>
        )}
      </Loaded>
    </VStack>
  );
}
