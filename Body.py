class Body:

    def __init__ (self, mass, heat_capacity, temperature):
        if mass <= 0:                                                                           #תנאי שמוודא שמהסה שמוזנת אכן גדולה מאפס
            raise ValueError('The mass must be greater than 0. Please enter a valid value.')    #במידה ומתקיים, מוחזר מסר למשתמש שיזין ערך תקין
        if heat_capacity <= 0:
            raise ValueError('The heat capacity must be greater than 0. Please enter a valid value.')
        if temperature < 0:
            raise ValueError('The temperature must be 0 or more. Please enter a valid value.')
        self.mass = mass
        self.heat_capacity = heat_capacity
        self.temperature = temperature

    def add_heat(self, added_heat):
        delta_temp = added_heat/(self.mass*self.heat_capacity)
        self.temperature = self.temperature + delta_temp
        return self.temperature

if __name__ == '__main__':
    body_1 = Body(100,0.15,200)
    # print(f"The temperature now is {body_1.temperature}")
    print(body_1.add_heat(20))
    # print(f"The temperature now is {body_1.temperature}")
    print(body_1.add_heat(-40))
    # print(f"The temperature now is {body_1.temperature}")