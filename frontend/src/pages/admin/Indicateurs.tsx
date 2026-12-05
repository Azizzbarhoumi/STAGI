/** CU32 (administrateur): the global indicators. */
import {VStack} from '@astryxdesign/core/VStack';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Indicators} from '../../components/Indicators';
import {Loaded} from '../../components/States';

export default function AdminIndicateursPage() {
  const data = useApi(() => call(api.GET('/admin/indicateurs')));
  return (
    <VStack gap={5}>
      <PageHeader title={t.indicators.globalTitle} description={t.indicators.text} />
      <Loaded state={data}>{d => <Indicators data={d} />}</Loaded>
    </VStack>
  );
}
