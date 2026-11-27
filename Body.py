class Body:

    def __init__ (self, mass , cap , temp):
        if self.mass <= 0:                                                       #תנאי שמוודא שמהסה שמוזנת אכן גדולה מאפס
            raise ValueError('The mass must be bigger then 0. Type fix one.')    #במידה ומתקיים, מוחזר מסר למשתמש שיזין ערך תקין
        if self.cap <= 0:
            raise ValueError('The heat capacity must be bigger then 0. Type fix one.')
        if self.temp < 0:
            raise ValueError('The temperature must be 0 or more. Type fix one.')
        self.mass = mass
        self.cap = cap
        self.temp = temp

    def add_heat (self,more_heat):
        self.more_heat = more_heat
        delta_heat = self.more_heat/(self.mass*self.cap)
        self.temp = self.temp + delta_heat
        return self.temp
