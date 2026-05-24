from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional
import json

app = FastAPI()


class Patient(BaseModel):

    id: Annotated[str, Field(..., description="id of the patient", examples=["p001"])]
    name: Annotated[
        str, Field(..., description="name of the patient", examples=["amit ghai"])
    ]
    city: Annotated[
        str, Field(..., description="enter your correct city", examples=["delhi"])
    ]
    age: Annotated[int, Field(..., gt=0, lt=120, description="enter your age")]
    gender: Annotated[
        Literal["male", "female", "others"],
        Field(..., description="gender of the patient"),
    ]
    height: Annotated[
        float, Field(..., gt=-0, description="height of the patient in mtrs")
    ]
    weight: Annotated[
        float, Field(..., gt=0, description="weight of the patient in kg")
    ]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight / (self.height**2), 2)

        return bmi

    @computed_field
    @property
    def verdict(self) -> str:

        if self.bmi < 18.5:
            return "underweight"
        elif self.bmi < 25:
            return "Normal"
        elif self.bmi < 30:
            return "Overweight"
        else:
            return "obese"


class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0)]
    gender: Annotated[
        Optional[Literal["male", "female", "others"]], Field(default=None)
    ]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]


def load_data():
    with open("patients.json", "r") as f:
        data = json.load(f)

    return data


def save_data(data):
    with open("patients.json", "w") as f:
        json.dump(data, f)


@app.get("/")
def hello():
    return {"message": "Patient Management System"}


@app.get("/about")
def about():
    return {"message": "Fully fucntional api to manage your patient record"}


@app.get("/view")
def view():
    data = load_data()

    return data


@app.get(
    "/patient/{patient_id}"
)  # yaha hamne patient_id ko as dynamic pass kiya hai in route taaki we can specify our path
def view_patient(
    patient_id: str = Path(
        description="this is the descp for the patient", example="p001(patient_id)"
    )
):  # is function mai ham patient_id ko as parameter pass kr rahe to get value, three dots in path function means ki yaha path required hai(good practice)
    # load all the patients
    data = load_data()

    if patient_id in data:
        return data[patient_id]

    raise HTTPException(status_code=404, detail="patient not found")


@app.get("/sort")
def sort_patients(
    sort_by: str = Query(..., description="sort on the basis of height,weight or bmi"),
    order: str = Query("asc", description="sort in asc or desc order"),
):

    valid_fields = ["height", "weight", "bmi"]

    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400, detail="invalid filed select from {valid_fileds}"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400, detail="invalid field select between asc and desc "
        )

    data = load_data()
    sorted_order = True if order == "desc" else False

    sorted_data = sorted(
        data.values(), key=lambda x: x.get(sort_by, 0), reverse=sorted_order
    )

    return sorted_data


@app.post("/create")
def create_patient(patient: Patient):

    # load existing data
    data = load_data()

    # check if the patient already  exists
    if patient.id in data:
        raise HTTPException(status_code=400, detail="patient already exist")

    # new patient add to the data base
    data[patient.id] = patient.model_dump(
        exclude=["id"]
    )  # serialization concept used here, here we excluding id from the the field we created so that vo copy na ho in data base nhi to duplicacy ka problem aa jayega and usko elxude krne se and data[patient.id ] mai baaki sab store hoga except id and new id create hogi -- nhi smjh aara to google krle bc

    # save into json file
    save_data(data)

    return JSONResponse(
        status_code=201, content={"message": "patient created successfully"}
    )


@app.put("/edit/{patient.id}")
def update_patient(patient_id: str, patient_update: PatientUpdate):

    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="patient not found")

    existing_patient_info = data[patient_id]

    updated_patient_info = patient_update.model_dump(
        exclude_unset=True
    )  # yaha hamne patient_update pe model_dump and exlcude_unset iskiye kiya kyuki to handle the updateed value agar ham ye nhi krte to client jo bhi upated value deta vo pure model pe lagta and sari values print hoti ( check exclude_unset docs for more)

    for (key,value) in (updated_patient_info.items()):  # exracting key and values items() dict se vlaues extract krne mai help krta hai
        existing_patient_info[key] = (value ) # hm item fetch kr rhe from updated patient info and changes kr rahe in existing one)

    # existing_patient_info -> pydantic object -> upated bmi + verdict -> pydantic object -> dict (this is flow state)
    existing_patient_info["id"] = patient_id
    patient_pydantic_obj = Patient(**existing_patient_info)

    existing_patient_info = patient_pydantic_obj.model_dump(exclude="id")

    # add this dict to data
    data[patient_id] = existing_patient_info

    # save data
    save_data(data)

    return JSONResponse(status_code=200, content={"message": "partient is updated"})


@app.delete("/delete/{patient_id}")
def delete_id(patient_id: str):

    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="patient not found")

    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200, content={"message": "patient is deleted"})
