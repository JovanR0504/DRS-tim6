// Jedno polje forme: natpis, sam input (children) i greška ispod njega.
// Upotreba:
//   <FormField id="email" label="Email" error={errors.email}>
//     <input id="email" ... />
//   </FormField>
// Input dobija id isti kao "id" ovde, da klik na natpis fokusira polje.
export default function FormField({ id, label, error, children }) {
  return (
    <div className={error ? 'field has-error' : 'field'}>
      <label htmlFor={id}>{label}</label>
      {children}
      {error && (
        <span id={`${id}-error`} className="field-error">
          {error}
        </span>
      )}
    </div>
  )
}
