/** CU31 Gérer les référentiels: skills, domains and cities (add, rename, delete when unused). */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {TextInput} from '@astryxdesign/core/TextInput';
import {List, ListItem} from '@astryxdesign/core/List';
import {TabList, Tab} from '@astryxdesign/core/TabList';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {Loaded} from '../../components/States';

type Kind = 'competences' | 'domaines' | 'villes';
type R = Schemas['ReferentielOut'];

export default function ReferentielsPage() {
  const refs = useApi(() => call(api.GET('/admin/referentiels')));
  const [kind, setKind] = useState<Kind>('competences');
  const [label, setLabel] = useState('');
  const [renaming, setRenaming] = useState<R | null>(null);
  const {run, isPending} = useRun();
  const done = async () => {
    await refs.reload();
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.refsTitle} description={t.admin.refsText} />
      <TabList value={kind} onChange={v => setKind(v as Kind)} hasDivider>
        {(['competences', 'domaines', 'villes'] as Kind[]).map(k => (
          <Tab key={k} value={k} label={t.admin.refsKinds[k]} />
        ))}
      </TabList>
      <Card>
        <HStack gap={2} vAlign="end" wrap="wrap">
          <TextInput label={t.admin.newEntry} value={label} onChange={setLabel} width={320} />
          <Button
            label={t.admin.add}
            variant="primary"
            isDisabled={!label.trim()}
            isLoading={isPending('add')}
            onClick={async () => {
              const r = await run('add', () => call(api.POST('/admin/referentiels/{kind}', {params: {path: {kind}}, body: {libelle: label.trim()}})), t.admin.refSaved);
              if (r) {
                setLabel('');
                await done();
              }
            }}
          />
        </HStack>
      </Card>
      <Loaded state={refs}>
        {data => (
          <Card padding={0}>
            <List hasDividers>
              {data[kind].map(r => (
                <ListItem
                  key={r.id}
                  label={r.libelle}
                  description={<Text type="supporting" color="secondary">{t.admin.used(r.nb_utilisations ?? 0)}</Text>}
                  endContent={
                    <HStack gap={1}>
                      <Button label={t.admin.rename} size="sm" variant="ghost" onClick={() => setRenaming(r)} />
                      {!r.nb_utilisations && (
                        <Button
                          label={t.common.delete}
                          size="sm"
                          variant="ghost"
                          isLoading={isPending(`d${r.id}`)}
                          onClick={async () => {
                            await run(`d${r.id}`, () => call(api.DELETE('/admin/referentiels/{kind}/{ref_id}', {params: {path: {kind, ref_id: r.id}}})), t.admin.refSaved);
                            await done();
                          }}
                        />
                      )}
                    </HStack>
                  }
                />
              ))}
            </List>
          </Card>
        )}
      </Loaded>
      <ConfirmDialog
        isOpen={!!renaming}
        title={renaming ? `${t.admin.rename} : ${renaming.libelle}` : ''}
        actionLabel={t.common.save}
        isDestructive={false}
        isPending={isPending('rename')}
        reason={{label: t.admin.newEntry, isRequired: true}}
        onCancel={() => setRenaming(null)}
        onConfirm={async libelle => {
          if (!renaming) return;
          await run('rename', () => call(api.PATCH('/admin/referentiels/{kind}/{ref_id}', {params: {path: {kind, ref_id: renaming.id}}, body: {libelle: libelle ?? ''}})), t.admin.refSaved);
          setRenaming(null);
          await done();
        }}
      />
    </VStack>
  );
}
