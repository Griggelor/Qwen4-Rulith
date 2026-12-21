#include "realtime45.h"
int main() { q4r45::realtime r; r.nano_width60=true; return r.nano60.next(3)!=3; }
