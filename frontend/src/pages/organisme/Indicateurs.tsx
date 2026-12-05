/** CU32 (représentant): the indicators of the organisme. */
import {VStack} from '@astryxdesign/core/VStack';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Indicators} from '../../components/Indicators';
import {Loaded} from '../../components/States';

export default function OrgIndicateursPage() {
  const data = useApi(() => call(api.GET('/organisme/indicateurs')));
  return (
    <VStack gap={5}>
      <PageHeader title={data.data ? t.indicators.orgTitle(data.data.perimetre) : t.nav.indicators} description={t.indicators.text} />
      <Loaded state={data}>{d => <Indicators data={d} />}</Loaded>
    </VStack>
  );
}
