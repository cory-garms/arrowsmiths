// All awards are in the HTML. JavaScript only adds the print shortcut and
// expands selection criteria while printing, then restores their prior state.
const printButton = document.getElementById('print-awards');
const criteria = document.getElementById('award-criteria');
let criteriaWasOpen = false;

printButton.hidden = false;
printButton.addEventListener('click', () => window.print());
window.addEventListener('beforeprint', () => {
  criteriaWasOpen = criteria.open;
  criteria.open = true;
});
window.addEventListener('afterprint', () => {
  criteria.open = criteriaWasOpen;
});
