/** The controls of the site: standarui parts, in the order and with the texts the Mira sheet expects. */
import { ButtonDoneLabel, ButtonLabel, ButtonLoadingIndicator, ButtonRoot } from "@/standarui/react/components/button";
import { DoneMark } from "@/standarui/react/components/button/composed-parts";
import { CheckMark } from "@/standarui/react/components/check-mark";
import { CheckboxControl, CheckboxHiddenInput, CheckboxIndicator, CheckboxLabel, CheckboxRoot } from "@/standarui/react/components/checkbox";
import { CheckboxGroupRoot } from "@/standarui/react/components/checkbox-group";
import { RadioGroupIndicator, RadioGroupItem, RadioGroupItemHiddenInput, RadioGroupItemText, RadioGroupRoot } from "@/standarui/react/components/radio-group";
import { SwitchControl, SwitchHiddenInput, SwitchLabel, SwitchRoot, SwitchThumb } from "@/standarui/react/components/switch";
import { Symbol } from "@miralabs-tech/icones/adapters/react/Symbol.tsx";
import type { SymbolData } from "@miralabs-tech/icones";
import warning from "@miralabs-tech/icones/esm/exclamationmark.triangle.js";
import { type CSSProperties, type ReactNode, type Ref, useState } from "react";

export const Icon = ({ of }: { readonly of: SymbolData }) => <Symbol symbol={of} weight="semibold" size="20px" />;

interface ToggleProps {
  readonly label: string;
  readonly on: boolean;
  readonly onChange: (on: boolean) => void;
}

export const Toggle = ({ label, on, onChange }: ToggleProps) => (
  <SwitchRoot checked={on} onCheckedChange={(d) => onChange(d.checked)}>
    <SwitchHiddenInput />
    <SwitchControl>
      <SwitchThumb />
    </SwitchControl>
    <SwitchLabel>{label}</SwitchLabel>
  </SwitchRoot>
);

export interface Choice<V extends string> {
  readonly value: V;
  readonly content: ReactNode;
  readonly style?: CSSProperties;
}

interface GroupProps<V extends string, Value> {
  readonly className: string;
  readonly label: string;
  readonly value: Value;
  readonly onChange: (value: Value) => void;
  readonly options: readonly Choice<V>[];
}

export const Checks = <V extends string>({ className, label, value, onChange, options }: GroupProps<V, readonly V[]>) => (
  <CheckboxGroupRoot className={className} aria-label={label} value={value} onValueChange={(d) => onChange(d.value as readonly V[])}>
    {options.map((o) => (
      <CheckboxRoot key={o.value} value={o.value} style={o.style}>
        <CheckboxHiddenInput />
        <CheckboxControl>
          <CheckboxIndicator>{value.includes(o.value) ? <CheckMark drawn /> : null}</CheckboxIndicator>
        </CheckboxControl>
        <CheckboxLabel>{o.content}</CheckboxLabel>
      </CheckboxRoot>
    ))}
  </CheckboxGroupRoot>
);

interface ChoicesProps<V extends string> extends GroupProps<V, V> {
  /** The shard of the logo slides to the chosen line. */
  readonly shard?: boolean;
  readonly ref?: Ref<HTMLDivElement>;
}

export const Choices = <V extends string>({ className, label, value, onChange, options, shard, ref }: ChoicesProps<V>) => (
  <RadioGroupRoot ref={ref} data-snav="container" className={className} aria-label={label} value={value} onValueChange={(d) => d.value !== null && onChange(d.value as V)}>
    {shard ? <RadioGroupIndicator data-mira="shard" /> : null}
    {options.map((o) => (
      <RadioGroupItem key={o.value} value={o.value} style={o.style}>
        <RadioGroupItemHiddenInput />
        <RadioGroupItemText>{o.content}</RadioGroupItemText>
      </RadioGroupItem>
    ))}
  </RadioGroupRoot>
);

export const Fault = ({ children, id }: { readonly children: ReactNode; readonly id?: string }) => (
  <span id={id} role="alert" data-part="field:error-text">
    <Icon of={warning} />
    {children}
  </span>
);

interface ActionProps {
  readonly idle: string;
  readonly busy: string;
  readonly done: string;
  readonly failed: string;
  readonly run: () => Promise<void>;
  readonly variant?: "filled" | "gray";
  readonly disabled?: boolean;
}

/** A button that says how its action ends. Its three texts share one cell, so it never changes width. */
export function Action({ idle, busy, done, failed, run, variant = "gray", disabled = false }: ActionProps) {
  const [fault, setFault] = useState(false);
  const action = async () => {
    setFault(false);
    try {
      await run();
    } catch (cause) {
      setFault(true);
      throw cause;
    }
  };
  return (
    <div className="action">
      <ButtonRoot variant={variant} disabled={disabled} action={action} loadingText={busy} doneText={done} doneDuration={2400}>
        <ButtonLabel>{idle}</ButtonLabel>
        <span className="busy" aria-hidden="true">
          <ButtonLoadingIndicator />
          {busy}
        </span>
        <ButtonDoneLabel>
          <DoneMark />
          {done}
        </ButtonDoneLabel>
      </ButtonRoot>
      {fault ? <Fault>{failed}</Fault> : null}
    </div>
  );
}
