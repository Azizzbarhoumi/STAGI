/**
 * A Table on wide screens; on phones (under 768 px) the same rows as one List with dividers, as the Astryx Table
 * docs advise: the first column (or `primaryKey`) is the row's label, the other columns are listed under it with
 * their header. Takes the same `data`, `columns` and `idKey` as Table.
 */
import type {ReactNode} from 'react';
import {Table} from '@astryxdesign/core/Table';
import {List, ListItem} from '@astryxdesign/core/List';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Text} from '@astryxdesign/core/Text';
import {useMediaQuery} from '@astryxdesign/core/hooks';

export interface Column<T> {
  key: string;
  header: ReactNode;
  renderCell?: (row: T) => ReactNode;
}

interface Props<T> {
  data: T[];
  columns: Column<T>[];
  idKey: keyof T & string;
  hasHover?: boolean;
  /** Column shown as the row's label on phones (default: the first column). */
  primaryKey?: string;
}

const cell = <T,>(c: Column<T>, row: T): ReactNode =>
  c.renderCell ? c.renderCell(row) : String((row as Record<string, unknown>)[c.key] ?? '');

export function ResponsiveTable<T extends Record<string, unknown>>({data, columns, idKey, hasHover, primaryKey}: Props<T>) {
  const isNarrow = useMediaQuery('(max-width: 767px)');
  if (!isNarrow) return <Table data={data} columns={columns} idKey={idKey} hasHover={hasHover} />;
  const primary = columns.find(c => c.key === primaryKey) ?? columns[0];
  const rest = columns.filter(c => c !== primary);
  return (
    <List hasDividers>
      {data.map(row => (
        <ListItem
          key={String(row[idKey])}
          itemKey={String(row[idKey])}
          align="start"
          label={cell(primary, row)}
          description={
            <VStack gap={2} hAlign="stretch">
              {rest.map(c =>
                c.header ? (
                  <HStack key={c.key} gap={2} vAlign="center" wrap="wrap">
                    <Text type="supporting" color="secondary">
                      {c.header}
                    </Text>
                    {cell(c, row)}
                  </HStack>
                ) : (
                  <HStack key={c.key} wrap="wrap">
                    {cell(c, row)}
                  </HStack>
                ),
              )}
            </VStack>
          }
        />
      ))}
    </List>
  );
}
